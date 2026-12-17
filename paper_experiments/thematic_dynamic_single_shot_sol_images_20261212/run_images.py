"""Run the matched Sol image experiment through the existing Batch lifecycle."""
import argparse
import fcntl
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from openai import OpenAI
from paper_experiments.thematic_dynamic_single_shot_sol_batch_20261212 import run as batch
from src.connectors.pdf_connector import b64

OUT = ROOT / "real_runs/thematic-dynamic-single-shot-sol-images-20261212"
STATE = OUT / "state.json"
MODE = "multimodal"
DPI = 150
IMAGE_TOKENS_BOUND = 6000
MAX_BATCH_BYTES = 145_000_000
# Preserve the EUR 20 envelope after the text Batch's USD 1.94 estimate.
BUDGET = 15_560_000


def extractor(cfg, strategy, client=None):
    return batch.dynamic.DynamicExtractor(client, "openai", MODE, strategy,
        schema_dir=cfg["schema_dir"], prompt_dir=cfg["prompt_dir"],
        example_files=[batch.dynamic.EXAMPLE_SLOT] if strategy == "few-shot" else None,
        temperature=None, max_output_tokens=batch.MAX_OUTPUT, ascii_normalize=False,
        write_text_cache=False, prompt_layout="system-v1")


def plan():
    path = HERE / "plan.json"
    if batch.runtime.sha(path) != (HERE / "plan.sha256").read_text().strip():
        raise ValueError("The image Batch plan fingerprint changed")
    result = json.loads(path.read_bytes())
    assert result["mode"] == MODE and result["image_dpi"] == DPI
    for name, digest in result["files"].items():
        if batch.runtime.sha(ROOT / name) != digest:
            raise ValueError(f"Frozen image Batch file changed: {name}")
    return result


def input_bound(request):
    system, user = request["messages"]
    assert system["role"] == "system" and user["role"] == "user"
    text, *images = user["content"]
    assert text["type"] == "text" and images
    assert all(pic["image_url"]["detail"] == "high" for pic in images)
    text_bytes = len(system["content"].encode()) + len(text["text"].encode()) + 256
    tokens = text_bytes + IMAGE_TOKENS_BOUND * len(images)
    assert tokens < 272_000  # All requests stay in the published short-context tier.
    return tokens


def upper_cost(request):
    return batch.INPUT_RATE * input_bound(request) + batch.OUTPUT_RATE * request["max_completion_tokens"]


def request_bodies(prepared):
    images = {doc: [dict(type="image_url", image_url=dict(
        url="data:image/jpeg;base64," + b64((ROOT / path).read_bytes()), detail="high"))
        for path in pages] for doc, pages in prepared["page_images"].items()}
    requests = []
    for item in batch.read_jsonl(HERE / "request_texts.jsonl"):
        cid = item["custom_id"]
        user = item["body"]["messages"][1]
        user["content"] = [dict(type="text", text=user["content"]),
                           *images[prepared["cases"][cid]["document"]]]
        requests.append(item)
    assert len(requests) == 150 and {item["custom_id"] for item in requests} == set(prepared["cases"])
    return requests


def serialize(row):
    return (json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def next_shard(state, requests):
    pending = [row for row in requests if row["custom_id"] not in state["results"]]
    if not pending:
        return False
    reserved = 0
    ids = []
    path = OUT / "inputs" / f"wave-{len(state['shards'])+1:02}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".partial")
    with temp.open("wb") as stream:
        for row in pending[:state["request_limit"]]:
            cost = upper_cost(row["body"])
            line = serialize(row)
            if state["charge"] + reserved + cost > BUDGET or stream.tell() + len(line) > MAX_BATCH_BYTES:
                break
            reserved += cost
            ids.append(row["custom_id"])
            stream.write(line)
    if not ids:
        temp.unlink()
        raise RuntimeError(f"Image Batch guard reached at ${state['charge']/1e6:.2f} before next submission")
    temp.replace(path)
    state["shards"].append(dict(path=str(path.relative_to(OUT)), ids=ids,
                                sha256=batch.runtime.sha(path), reserved=reserved))
    batch.write_json(STATE, state)
    print(f"Image wave: {len(ids)} calls, {path.stat().st_size/1e6:.1f} MB, "
          f"reserved ${reserved/1e6:.2f}", flush=True)
    return True


def import_answer(cfg, case, response, batch_id):
    value = response["body"]
    if value["model"] != batch.MODEL and not value["model"].startswith(batch.MODEL + "-"):
        raise ValueError(f"Unexpected response model: {value['model']}")
    choice, = value["choices"]
    usage = value["usage"]
    reason = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
    reply = (choice["message"].get("content") or "", usage["prompt_tokens"], usage["completion_tokens"], reason, 0)
    client = SimpleNamespace(model=batch.MODEL, protocol="openai", clear_history=lambda: None,
        send_pdf_request=lambda *args, **kwargs: reply,
        runtime_info=dict(batch_id=batch_id, request_id=response.get("request_id"),
                          latency_measured=False, image_dpi=DPI, image_detail="high",
                          model_returned=value["model"], max_completion_tokens=batch.MAX_OUTPUT, reasoning_effort="low"))
    with patch.object(batch.workflow, "build_prompt", batch.dynamic.build_prompt):
        result = extractor(cfg, case["strategy"], client).extract_section(case["pdf"], case["theme"])
    result.finish_reason = choice.get("finish_reason")
    result.refusal = choice["message"].get("refusal")
    result.raw_api_response = value
    result.response_source = "content"
    assert result.prompt_sha1 == case["prompt_sha1"] and result.input_chars == 0
    assert result.example_sources == case["example_sources"] and result.mode == MODE
    batch.workflow.save_result(result, OUT / "raw" / batch.MODEL)
    return str((OUT / "raw" / batch.MODEL / result.strategy / result.filename()).relative_to(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "status"))
    args = parser.parse_args()
    prepared = plan()
    with patch.multiple(batch, HERE=HERE, OUT=OUT, STATE=STATE, BUDGET=BUDGET,
                        upper_cost=upper_cost, next_shard=next_shard, import_answer=import_answer):
        state = batch.load_state(prepared)
        if args.action == "status":
            print(json.dumps(dict(prepared=len(prepared["cases"]), imported=len(state["results"]),
                uncached_cost_usd=state["charge"]/1e6,
                waves=[dict(id=s.get("batch"), count=len(s["ids"]), status=s.get("last_status")) for s in state["shards"]])))
            return
        opts = batch.protocol.sol_connection("openai", batch.protocol.SOL_ENDPOINT, False)
        with (OUT / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            state = batch.load_state(prepared)
            with OpenAI(**opts, max_retries=0, timeout=600) as api, batch.protocol.serving("sol"):
                batch.run(api, batch.load_config(), prepared, state, request_bodies(prepared))


if __name__ == "__main__":
    main()
