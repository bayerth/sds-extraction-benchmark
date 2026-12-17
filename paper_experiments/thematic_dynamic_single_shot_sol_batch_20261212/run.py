"""Submit, collect and budget the matched GPT-6.2 Sol thematic Batch requests."""
import argparse
import fcntl
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from openai import APIConnectionError, APIStatusError, OpenAI

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from paper_experiments.thematic_dynamic_single_shot_20261211 import run as dynamic
from paper_experiments.thematic_r2_seven_runs_20261211 import protocol
from src import run_sol_paper_batch as provider_batch

runtime, runner, workflow = dynamic.runtime, dynamic.runner, dynamic.workflow
OUT = ROOT / "real_runs/thematic-dynamic-single-shot-sol-batch-20261212"
STATE = OUT / "state.json"
MODEL = provider_batch.MODEL
URL = provider_batch.URL
ARMS = ("zero-shot", "few-shot")
MAX_OUTPUT = 32768
BUDGET = 17_500_000  # USD microdollars, includes room below the EUR 20 ceiling.
INPUT_RATE = 1  # Batch USD 1 per million uncached input tokens.
OUTPUT_RATE = 5  # Batch USD 5 per million output tokens, including reasoning.
MAX_REQUESTS = 75


def load_config():
    return runner.load_config(ROOT / "configs/thematic-r2-r2-seven/gpt-6.2-sol-seven-real-low.yaml")


def extractor(cfg, strategy, client=None):
    return dynamic.DynamicExtractor(client, "openai", "pymupdf", strategy,
        schema_dir=cfg["schema_dir"], prompt_dir=cfg["prompt_dir"],
        example_files=[dynamic.EXAMPLE_SLOT] if strategy == "few-shot" else None,
        text_cache_dir=OUT / "text-cache", temperature=None, max_output_tokens=MAX_OUTPUT,
        ascii_normalize=False, write_text_cache=False, prompt_layout="system-v1")


def body(request):
    return dict(model=MODEL, reasoning_effort="low", max_completion_tokens=MAX_OUTPUT,
                messages=[dict(role="system", content=request["system_message"]),
                          dict(role="user", content=request["user_message"])])


def upper_cost(request):
    # Byte-level tokenization upper bound plus a margin for message framing.
    max_input = sum(len(msg["content"].encode("utf-8")) for msg in request["messages"]) + 256
    assert max_input < 272000  # Only short-context Batch rates apply.
    return INPUT_RATE * max_input + OUTPUT_RATE * request["max_completion_tokens"]


def actual_cost(usage):
    prompt, output = usage["prompt_tokens"], usage["completion_tokens"]
    assert isinstance(prompt, int) and isinstance(output, int) and min(prompt, output) >= 0
    return INPUT_RATE * prompt + OUTPUT_RATE * output


def write_json(path, value):
    temp = path.with_suffix(path.suffix + ".partial")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    temp.replace(path)


def frozen_plan():
    plan_path = HERE / "plan.json"
    if runtime.sha(plan_path) != (HERE / "plan.sha256").read_text().strip():
        raise ValueError("The batch plan fingerprint changed")
    plan = json.loads(plan_path.read_bytes())
    for path, digest in plan["files"].items():
        if runtime.sha(ROOT / path) != digest:
            raise ValueError(f"Frozen batch file changed: {path}")
    return plan


def read_jsonl(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def load_state(plan):
    if STATE.exists():
        current = json.loads(STATE.read_bytes())
        assert current["plan"] == runtime.sha(HERE / "plan.json")
        return current
    return dict(plan=runtime.sha(HERE / "plan.json"), shards=[], results={}, charge=0,
                request_limit=MAX_REQUESTS, failures={})


def next_shard(state, requests):
    pending = [row for row in requests if row["custom_id"] not in state["results"]]
    if not pending:
        return False
    reserved = state["charge"]
    rows = []
    for row in pending[:state["request_limit"]]:
        cost = upper_cost(row["body"])
        if reserved + cost > BUDGET:
            break
        reserved += cost
        rows.append(row)
    if not rows:
        raise RuntimeError(f"Batch budget guard reached at ${state['charge'] / 1e6:.2f} before next submission")
    path = OUT / "inputs" / f"wave-{len(state['shards'])+1:02}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    state["shards"].append(dict(path=str(path.relative_to(OUT)), ids=[row["custom_id"] for row in rows],
                                sha256=runtime.sha(path), reserved=reserved-state["charge"]))
    write_json(STATE, state)
    print(f"Wave of {len(rows)} requests, reserved at most ${(reserved-state['charge']) / 1e6:.2f} at Batch rates", flush=True)
    return True


def import_answer(cfg, case, response, batch_id):
    pdf, section, strategy = case["pdf"], case["theme"], case["strategy"]
    value = response["body"]
    if value["model"] != MODEL and not value["model"].startswith(MODEL + "-"):
        raise ValueError(f"Unexpected response model: {value['model']}")
    choice, = value["choices"]
    usage = value["usage"]
    reason = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
    reply = (choice["message"].get("content") or "", usage["prompt_tokens"],
             usage["completion_tokens"], reason, 0)
    client = SimpleNamespace(model=MODEL, protocol="openai", runtime_info=dict(
        batch_id=batch_id, request_id=response.get("request_id"), latency_measured=False,
        model_returned=value["model"], max_completion_tokens=MAX_OUTPUT, reasoning_effort="low"))
    with patch.object(workflow, "build_prompt", dynamic.build_prompt), patch.object(workflow, "send_text", return_value=reply):
        result = extractor(cfg, strategy, client).extract_section(pdf, section)
    result.finish_reason = choice.get("finish_reason")
    result.refusal = choice["message"].get("refusal")
    result.raw_api_response = value
    result.response_source = "content"
    assert result.prompt_sha1 == case["prompt_sha1"] and result.input_chars == case["input_chars"]
    assert result.example_sources == case["example_sources"]
    workflow.save_result(result, OUT / "raw" / MODEL)
    return str((OUT / "raw" / MODEL / result.strategy / result.filename()).relative_to(ROOT))


def download(api, file_id):
    target = OUT / "responses" / f"{file_id}.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file():
        temp = target.with_suffix(".partial")
        api.files.content(file_id).write_to_file(temp)
        temp.replace(target)
    return read_jsonl(target)


def collect(api, cfg, plan, state, shard, requests):
    batch = api.batches.retrieve(shard["batch"])
    counts = batch.request_counts
    status = (batch.status, counts.completed if counts else 0, counts.failed if counts else 0)
    if list(status) != shard.get("last_status"):
        print(f"{batch.id}: {status[0]}, {status[1]}/{len(shard['ids'])} complete, {status[2]} failed", flush=True)
        shard["last_status"] = list(status)
        write_json(STATE, state)
    if batch.status not in provider_batch.TERMINAL:
        return False
    rows = {}
    for file_id in (batch.output_file_id, batch.error_file_id):
        if file_id:
            for row in download(api, file_id):
                cid = row["custom_id"]
                assert cid in shard["ids"] and cid not in rows
                rows[cid] = row
    errors = [item.code for item in (batch.errors.data if batch.errors else [])]
    if errors and "token_limit_exceeded" not in errors:
        raise RuntimeError(f"Batch {batch.id} rejected by provider: {errors}")
    if "token_limit_exceeded" in errors:
        assert not rows and status[1] == 0
        state["request_limit"] = max(1, len(shard["ids"]) // 2)
        print(f"Batch queue rejected the wave, retrying with at most {state['request_limit']} requests", flush=True)
    blocked = []
    for cid in shard["ids"]:
        row = rows.get(cid, {})
        response = row.get("response") or {}
        if response.get("status_code") == 200:
            billed = actual_cost(response["body"]["usage"])
            assert billed <= upper_cost(requests[cid]["body"])
            state["charge"] += billed
            state["results"][cid] = import_answer(cfg, plan["cases"][cid], response, batch.id)
        else:
            if response.get("body", {}).get("usage"):
                state["charge"] += actual_cost(response["body"]["usage"])
            reason = (row.get("error") or {}).get("code")
            http_status = response.get("status_code")
            if http_status in (400, 401, 403, 404, 422) or (batch.status == "completed" and not row):
                blocked.append(cid)
            if "token_limit_exceeded" not in errors or len(shard["ids"]) == 1:
                state["failures"][cid] = state["failures"].get(cid, 0) + 1
    shard.update(imported=True, status=batch.status, errors=errors, output_file=batch.output_file_id, error_file=batch.error_file_id)
    write_json(STATE, state)
    print(f"{len(state['results'])}/150 new responses imported. Uncached-rate cost ${state['charge']/1e6:.4f}", flush=True)
    if blocked or any(attempts >= 3 and cid not in state["results"] for cid, attempts in state["failures"].items()):
        raise RuntimeError(f"Persistent Batch case failures ({len(blocked)} rejected rows); inspect state and responses")
    return True


def run(api, cfg, plan, state, ordered):
    requests = {row["custom_id"]: row for row in ordered}
    while True:
        try:
            active = next((shard for shard in state["shards"] if not shard.get("imported")), None)
            if active is None:
                if not next_shard(state, ordered):
                    break
                active = state["shards"][-1]
            if not active.get("batch"):
                with patch.object(provider_batch, "BASE", OUT), patch.object(provider_batch, "STATE", STATE):
                    provider_batch.submit(api, state, one=True)
            if collect(api, cfg, plan, state, active, requests):
                continue
        except (APIConnectionError, APIStatusError) as error:
            if isinstance(error, APIStatusError) and error.status_code < 500 and error.status_code not in (408, 429):
                raise
            print(f"Temporary Batch API error ({type(error).__name__}); checking again in 60 seconds.", flush=True)
        time.sleep(60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "status"))
    args = parser.parse_args()
    plan = frozen_plan()
    state = load_state(plan)
    if args.action == "status":
        print(json.dumps(dict(prepared=len(plan["cases"]), imported=len(state["results"]),
                              charge_usd=state["charge"]/1e6, waves=state["shards"])))
        return
    cfg = load_config()
    options = protocol.sol_connection("openai", protocol.SOL_ENDPOINT, False)
    with (OUT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = load_state(plan)
        with OpenAI(**options, max_retries=0, timeout=90) as api, protocol.serving("sol"):
            run(api, cfg, plan, state, read_jsonl(HERE / "requests.jsonl"))


if __name__ == "__main__":
    main()
