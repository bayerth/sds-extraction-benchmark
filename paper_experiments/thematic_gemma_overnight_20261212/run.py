"""Run and score E4B full-page images first, followed by 31B text."""
import argparse
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

import httpx
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from paper_experiments.thematic_dynamic_single_shot_20261211 import run as dynamic
from src.experiment_protocol import run_protocol
from src.run_gemma_paper_once import transient_api_error, verify_loaded_31b

runtime, runner, workflow = dynamic.runtime, dynamic.runner, dynamic.workflow
MODELS = ("e4b-images", "31b-text")
ARMS = ("zero-shot", "single-shot")
THEMES = runtime.contract.THEMES
OUT = ROOT / "real_runs/thematic-gemma-overnight-20261212"
SECTION_LOCK = ROOT / "real_runs/20261209-v3-r4-s01/gemma-4-31b/real-none-gguf-1x/.section-run.lock"


def timestamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def section_active():
    if not SECTION_LOCK.is_file():
        return False
    with SECTION_LOCK.open("r") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(stream, fcntl.LOCK_UN)
        return False


def observe(model, event, **fields):
    with (OUT / "events.jsonl").open("a") as stream:
        stream.write(json.dumps(dict(time=timestamp(), model=model, event=event,
                                     section_31b_active=section_active(), **fields)) + "\n")


def load(model, arm):
    path = HERE / f"{model}-{arm}.yaml"
    cfg = runner.load_config(path)
    cfg["config_file"] = str(path.relative_to(ROOT))
    return cfg


def paths(cfg):
    indexed = {}
    for path in sorted(Path(cfg["extraction_dir"]).rglob("*.json")):
        if not path.name.startswith(("pymupdf_", "multi_modal_")):
            continue
        row = json.loads(path.read_bytes())
        key = (row["doc_id"], row["section"])
        if key in indexed:
            raise ValueError(f"Duplicate response for {key} under {cfg['extraction_dir']}")
        indexed[key] = path
    return indexed


def archived(model, arm):
    entries = json.loads((HERE / "reused.json").read_bytes())[model][arm]
    result = {}
    for item in entries:
        path = ROOT / item["path"]
        assert runtime.sha(path) == item["sha256"]
        result[item["document"], item["theme"]] = path
    return result


def keys(cfg):
    return {(doc, theme) for doc in cfg["documents"] for theme in cfg["sections"]}


def request_extractor(cfg):
    return dynamic.DynamicExtractor(None, "lmstudio", cfg["modes"][0], cfg["strategies"][0],
        schema_dir=cfg["schema_dir"], prompt_dir=cfg["prompt_dir"], example_files=cfg.get("example_files"),
        ascii_normalize=False, write_text_cache=False, text_cache_dir=cfg["text_cache_dir"],
        prompt_layout=cfg["prompt_layout"], structured_output=False)


def verify_response(row, cfg, request):
    assert row["model"] == cfg["models"][0]["model"] and row["mode"] == cfg["modes"][0]
    assert row["strategy"] == cfg["strategies"][0] and row["repetition"] == 0
    assert row["prompt_layout"] == cfg["prompt_layout"] and not row["structured_output"]
    assert row["model_runtime"]["context_length_loaded"] == cfg["context_length"]
    assert not runner.is_api_failure(row)
    if row["data"] is not None:
        assert row["postprocessing_policy"] == cfg["postprocessing_policy"]
    assert row["prompt_sha1"] == dynamic.prompt_hash(request["system_message"])
    assert row["input_chars"] == request["input_chars"] and row["example_sources"] == request["example_sources"]


def run_arm(model, cfg):
    verifier = verify_loaded_31b if model == "31b-text" else dynamic.parent.verify_selection
    original_extract = workflow.SDSExtractor.extract_section
    original_save = workflow.save_result
    delay = 15
    while True:
        saved_error = None

        def observe_request(extractor, *args, **kwargs):
            start, active_start = timestamp(), section_active()
            row = original_extract(extractor, *args, **kwargs)
            row.model_runtime = {**(row.model_runtime or {}), "overnight_request": dict(
                started=start, ended=timestamp(), section_31b_at_start=active_start,
                section_31b_at_end=section_active())}
            return row

        def save(row, directory):
            nonlocal saved_error, delay
            path = original_save(row, directory)
            if runner.is_api_failure(vars(row)):
                saved_error = row.api_error
            else:
                delay = 15
            return path

        try:
            with run_protocol(cfg):
                verifier(cfg)
            with patch.object(dynamic.DynamicExtractor, "extract_section", observe_request), patch.object(
                workflow, "SDSExtractor", dynamic.DynamicExtractor
            ), patch.object(workflow, "build_prompt", dynamic.build_prompt), patch.object(workflow, "save_result", save):
                runner.run(cfg)
            results = paths(cfg)
            if set(results) != keys(cfg) or any(runner.is_api_failure(json.loads(p.read_bytes())) for p in results.values()):
                raise RuntimeError(f"Incomplete arm {cfg['config_file']}")
            return
        except (ConnectionError, httpx.TransportError) as error:
            detail = str(error)
        except httpx.HTTPStatusError as error:
            if not transient_api_error({"http_status": error.response.status_code, "response_body": error.response.text}):
                raise
            detail = f"HTTP {error.response.status_code}"
        except RuntimeError as error:
            if not str(error).startswith("API failure saved;") or not transient_api_error(saved_error):
                raise
            detail = str(error)
        observe(model, "transient_retry", detail=detail, retry_in_s=delay)
        print(f"Temporary LM Studio issue: {detail}. Resuming in {delay}s.", flush=True)
        time.sleep(delay)
        delay = min(delay * 2, 60)


def run_models(models):
    runtime.verify()
    load_dotenv(ROOT / ".env", override=False)
    with (OUT / ".overnight.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with dynamic.parent.protocol.serving("e4b"):
            for model in models:
                output = HERE / model / "results.json"
                if output.is_file():
                    from analyze import complete
                    complete(model)
                    continue
                observe(model, "start")
                print(f"Starting {model}; section 31B launch active={section_active()}", flush=True)
                for arm in ARMS:
                    run_arm(model, load(model, arm))
                from analyze import complete
                complete(model)
                observe(model, "complete")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "status"))
    parser.add_argument("--model", choices=MODELS)
    args = parser.parse_args(argv)
    os.chdir(ROOT)
    models = (args.model,) if args.model else MODELS
    if args.action == "status":
        for model in models:
            for arm in ARMS:
                cfg = load(model, arm)
                rows = [json.loads(p.read_bytes()) for p in paths(cfg).values()]
                print(json.dumps(dict(model=model, arm=arm, planned=len(keys(cfg)), stored=len(rows),
                    api_failed=sum(runner.is_api_failure(row) for row in rows), reused=len(archived(model, arm)))))
        return
    run_models(models)


if __name__ == "__main__":
    from src.pretest_logging import run_logged
    run_logged(Path(__file__))
