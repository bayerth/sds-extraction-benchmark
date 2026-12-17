"""Prepare, submit and collect the one-repetition Sol paper benchmark."""
import argparse
import fcntl
import json
import os
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from dotenv import dotenv_values
from openai import APIStatusError, APIConnectionError, OpenAI

from src import run_experiments_paper as paper
from src import sds_workflow as wf
from src.connectors.pdf_connector import render_pdf_pages, b64

MODEL = 'gpt-6.2-sol'
BASE = paper.ROOT / 'real_runs/sol62-paper-batch-low-r1'
STATE = BASE / 'state.json'
URL = '/v1/chat/completions'
LIMIT = 150_000_000
TERMINAL = {'completed', 'expired', 'cancelled', 'failed'}


def save(state):
    temp = STATE.with_suffix('.partial')
    temp.write_text(json.dumps(state, indent=2))
    temp.replace(STATE)


def parts():
    configs = paper.load_plan(paper.PLAN_DIR / 'gpt-6.1-sol-real-low.yaml')
    for cfg in configs:
        group = Path(cfg['extraction_dir']).name
        cfg.update(repetitions=1, extraction_dir=str(BASE / 'raw' / group),
                   text_cache_dir=str(BASE / 'text-cache'), output_dir=str(BASE / 'evaluations'),
                   models=[dict(provider='openai', protocol='openai', model=MODEL,
                                max_output_tokens=32768, client_kwargs=dict(pdf_mode='images', image_dpi=150))],
                   connection=dict(local=False, base_url='https://api.openai.com/v1'),
                   context_length=None, context_length_few_shot=None)
    return configs


def extractor(cfg, mode, strategy, client):
    return wf.SDSExtractor(client, 'openai', mode, strategy, exclude_example_docs=cfg['documents'],
                           **{key: cfg[key] for key in ('prompt_dir', 'schema_dir', 'text_cache_dir',
                              'ground_truth_dir', 'prompt_layout', 'ascii_normalize', 'temperature',
                              'example_dir', 'sds_example_dir', 'ground_truth_example_dir')})


@lru_cache(maxsize=1)
def images(pdf):
    return [dict(type='image_url', image_url=dict(url='data:image/jpeg;base64,' + b64(page), detail='high'))
            for page in render_pdf_pages(pdf, dpi=150)]


def prepare(configs):
    state = dict(manifest=paper.r4.sha(paper.MANIFEST), cases={}, shards=[], results={})
    (BASE / 'inputs').mkdir(exist_ok=True)
    stream = None
    try:
        for index, cfg in enumerate(configs):
            paper.r4._bind_extraction(cfg, cfg['paper_manifest_sha256'])
            with paper.policy_runtime(cfg):
                for pdf in paper.runner.documents(cfg):
                    for mode in cfg['modes']:
                        for strategy in cfg['strategies']:
                            ex = extractor(cfg, mode, strategy, SimpleNamespace(model=MODEL))
                            for section in cfg['sections']:
                                cid = f'{pdf.stem}.{section[:2]}.{mode}.{strategy}'
                                req = ex.prepare_section_request(pdf, section)
                                content = req['user_message']
                                if mode == 'multimodal':
                                    content = [dict(type='text', text=content), *images(pdf)]
                                    if req['trailing_text']:
                                        content.append(dict(type='text', text=req['trailing_text']))
                                body = dict(model=MODEL, reasoning_effort='low', max_completion_tokens=32768,
                                            messages=[dict(role='system', content=req['system_message']),
                                                      dict(role='user', content=content)])
                                line = json.dumps(dict(custom_id=cid, method='POST', url=URL, body=body),
                                                  ensure_ascii=False, separators=(',', ':')).encode() + b'\n'
                                if stream is None or stream.tell() + len(line) > LIMIT:
                                    if stream:
                                        stream.close()
                                    shard = dict(path=f'inputs/{len(state["shards"]):03d}.jsonl', ids=[])
                                    state['shards'].append(shard)
                                    stream = (BASE / shard['path']).open('wb')
                                stream.write(line)
                                shard['ids'].append(cid)
                                state['cases'][cid] = [index, str(pdf), section, mode, strategy]
    finally:
        if stream:
            stream.close()
        images.cache_clear()
    if len(state['cases']) != 960 or sum(len(s['ids']) for s in state['shards']) != 960:
        raise ValueError('Expected exactly 960 unique paper requests')
    for shard in state['shards']:
        shard['sha256'] = paper.r4.sha(BASE / shard['path'])
    save(state)
    print(f'Prepared 960 requests in {len(state["shards"])} files.', flush=True)
    return state


def submit(api, state, *, one=False):
    for shard in state['shards']:
        if shard.get('batch'):
            continue
        path = BASE / shard['path']
        if paper.r4.sha(path) != shard['sha256']:
            raise ValueError(f'Batch input changed: {path}')
        if not shard.get('file'):
            print(f'Uploading {path.name} ({path.stat().st_size / 1e6:.1f} MB)', flush=True)
            with path.open('rb') as stream:
                shard['file'] = api.files.create(file=stream, purpose='batch').id
            save(state)
        if shard.get('creating'):
            matches = [b for b in api.batches.list(limit=100) if b.input_file_id == shard['file']]
            if len(matches) != 1:
                raise RuntimeError(f'Unconfirmed batch creation for {shard["file"]}; inspect remote batches before retrying.')
            batch = matches[0]
        else:
            shard['creating'] = True
            save(state)
            try:
                batch = api.batches.create(input_file_id=shard['file'], endpoint=URL, completion_window='24h')
            except APIStatusError as exc:
                if 400 <= exc.status_code < 500 and exc.status_code != 408:
                    shard.pop('creating')
                    save(state)
                raise
        shard.update(batch=batch.id, status=batch.status)
        save(state)
        print(f'{path.name}: {batch.id} ({len(shard["ids"])} requests)', flush=True)
        if one:
            return


def import_answer(cfg, case, response, batch_id):
    _, pdf, section, mode, strategy = case
    body = response['body']
    choice = body['choices'][0]
    usage = body.get('usage') or {}
    reply = (choice['message'].get('content') or '', usage.get('prompt_tokens', 0),
             usage.get('completion_tokens', 0), (usage.get('completion_tokens_details') or {}).get('reasoning_tokens', 0), 0)
    client = SimpleNamespace(model=MODEL, protocol='openai', clear_history=lambda: None,
                             send_pdf_request=lambda *a, **k: reply,
                             runtime_info=dict(batch_id=batch_id, request_id=response.get('request_id'),
                                               latency_measured=False))
    with paper.policy_runtime(cfg), patch.object(wf, 'send_text', return_value=reply):
        result = extractor(cfg, mode, strategy, client).extract_section(pdf, section)
        result.finish_reason = choice.get('finish_reason')
        result.refusal = choice['message'].get('refusal')
        wf.save_result(result, Path(cfg['extraction_dir']) / MODEL)


def collect(api, configs, state):
    for shard in state['shards']:
        if not shard.get('batch') or shard.get('imported'):
            continue
        batch = api.batches.retrieve(shard['batch'])
        shard['status'] = batch.status
        print(batch.id, batch.status, batch.request_counts, flush=True)
        if batch.status not in TERMINAL:
            continue
        received = set()
        for file_id in (batch.output_file_id, batch.error_file_id):
            if not file_id:
                continue
            path = BASE / (file_id + '.jsonl')
            if not path.exists():
                temp = path.with_suffix('.partial')
                api.files.content(file_id).write_to_file(temp)
                temp.replace(path)
            with path.open() as stream:
                for line in stream:
                    row = json.loads(line)
                    cid = row['custom_id']
                    if cid not in shard['ids'] or cid in received:
                        raise ValueError(f'Unexpected or duplicate result: {cid}')
                    received.add(cid)
                    response = row.get('response') or {}
                    if response.get('status_code') == 200:
                        case = state['cases'][cid]
                        import_answer(configs[case[0]], case, response, batch.id)
                        state['results'][cid] = 'received'
                    else:
                        state['results'][cid] = 'aborted'
        missing = set(shard['ids']) - received
        if missing and batch.status == 'completed':
            raise ValueError(f'{batch.id}: completed batch missing {len(missing)} result lines')
        for cid in missing:
            state['results'][cid] = 'aborted'
        shard['errors'] = batch.errors.model_dump() if batch.errors else None
        if shard['errors']:
            print(shard['errors'], flush=True)
        shard['imported'] = True
        save(state)
    count = list(state['results'].values()).count('received')
    print(f'{count}/960 responses imported; {list(state["results"].values()).count("aborted")} technical failures.', flush=True)
    if count == 960 and not state.get('report'):
        state['report'] = str(paper.execute('evaluate', configs))
        save(state)
    if state.get('report'):
        print('Evaluation:', state['report'])


def add_retry_chunk(state, chunk):
    path = f'inputs/retry-{len(state["shards"]):03d}.jsonl'
    with (BASE / path).open('wb') as dest:
        dest.writelines(line for _, line in chunk)
    state['shards'].append(dict(path=path, ids=[cid for cid, _ in chunk], sha256=paper.r4.sha(BASE / path)))


def retry_files(state):
    if any(not shard.get('imported') for shard in state['shards']):
        raise ValueError('Collect all outstanding batches before retrying failures.')
    failed = {cid for cid, status in state['results'].items() if status == 'aborted'}
    for shard in list(state['shards']):
        ids = failed.intersection(shard['ids'])
        if not ids:
            continue
        path = BASE / shard['path']
        if paper.r4.sha(path) != shard['sha256']:
            raise ValueError(f'Original batch input changed: {path}')
        chunk = []
        with path.open('rb') as source:
            for line in source:
                cid = json.loads(line)['custom_id']
                if cid in ids:
                    chunk.append((cid, line))
                    if len(chunk) == 20:
                        add_retry_chunk(state, chunk)
                        chunk = []
        if chunk:
            add_retry_chunk(state, chunk)
        for cid in ids:
            del state['results'][cid]
        failed -= ids
    save(state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'submit', 'check', 'retry'])
    parser.add_argument('--watch', action='store_true', help='Poll once per minute until all submitted batches finish')
    args = parser.parse_args()
    os.chdir(paper.ROOT)
    BASE.mkdir(parents=True, exist_ok=True)
    configs = parts()
    while True:
        with (BASE / '.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not STATE.exists() and args.action not in ('prepare', 'submit'):
                raise SystemExit('No prepared run available.')
            state = json.loads(STATE.read_text()) if STATE.exists() else prepare(configs)
            if state['manifest'] != paper.r4.sha(paper.MANIFEST):
                raise ValueError('Paper manifest changed since preparation')
            if args.action == 'prepare':
                print('Prepared:', STATE)
                return
            key = dotenv_values(paper.ROOT / '.env', interpolate=False).get('OPENAI_API_KEY_NEW')
            if not key:
                raise ValueError('Missing OPENAI_API_KEY_NEW in .env')
            with OpenAI(api_key=key, base_url='https://api.openai.com/v1', max_retries=0) as api:
                if args.action == 'retry':
                    if all(s.get('imported') for s in state['shards']):
                        retry_files(state)
                    args.action = 'drain'
                if args.action == 'drain':
                    if not any(s.get('batch') and not s.get('imported') for s in state['shards']):
                        submit(api, state, one=True)
                elif args.action == 'submit':
                    if any(s['path'].startswith('inputs/retry-') and not s.get('imported') for s in state['shards']):
                        raise SystemExit('Resume the serial retry queue with retry --watch.')
                    submit(api, state)
                    if not args.watch:
                        return
                try:
                    collect(api, configs, state)
                except (APIConnectionError, APIStatusError) as exc:
                    if not args.watch or (isinstance(exc, APIStatusError)
                                         and exc.status_code < 500 and exc.status_code != 429):
                        raise
                    print(f'Temporary polling error: {type(exc).__name__}; checking again in 60s.', flush=True)
            if not args.watch or all(s.get('imported') for s in state['shards']):
                return
            if args.action != 'drain':
                if not all(s.get('batch') for s in state['shards']):
                    raise SystemExit('Submission incomplete; resume the retry queue with retry --watch.')
                args.action = 'check'
        time.sleep(60)


if __name__ == '__main__':
    main()
