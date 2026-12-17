"""Submit only the frozen R4 Sol CoT inputs and retrieve their Batch records."""
import argparse
import fcntl
import json
from unittest.mock import patch

from openai import OpenAI

import stage_hosted as stage

m = stage.m
batch = stage.images.batch
provider = batch.provider_batch
OUT = m.OUT / "sol-batch"
STATE = OUT / "state.json"
INDEX_SHA = "7af83dc19c2b94786f375a9ff4e3b9ce895841b2e41cd50a7d58bd428d821ef2"
PARTS = {"sol-text-cot-14.jsonl": 40, "sol-images-cot-13.jsonl": 13,
         "sol-images-cot-12.jsonl": 27}


def inputs():
    if m.runtime.sha(stage.INDEX) != INDEX_SHA:
        raise ValueError("Unexpected offline index")
    index = json.loads(stage.INDEX.read_bytes())["files"]
    expected = {stage.key(r) for r in stage.rows() if r["model"] == "Sol"}
    shards = []
    for name, count in PARTS.items():
        path = stage.STAGE / name
        meta = index[name]
        if m.runtime.sha(path) != meta["sha256"] or meta["count"] != count:
            raise ValueError(f"Changed input {name}")
        ids = []
        with path.open("rb") as stream:
            for line in stream:
                row = json.loads(line)
                if (row["method"], row["url"], row["body"]["model"]) != (
                        "POST", provider.URL, "gpt-6.2-sol"):
                    raise ValueError("Unexpected Sol endpoint or model")
                expected.remove(row["custom_id"])
                ids.append(row["custom_id"])
        if len(ids) != count:
            raise ValueError(name)
        shards.append(dict(path=str(path.relative_to(m.OUT)), ids=ids, sha256=meta["sha256"]))
    if expected:
        raise ValueError("Missing Sol cases")
    return shards


def refresh(api, state):
    for part in state["shards"]:
        if not part.get("batch"):
            print(part["path"], "not submitted")
            continue
        job = api.batches.retrieve(part["batch"])
        if job.input_file_id != part["file"]:
            raise ValueError("Unexpected batch input")
        record = job.model_dump(mode="json")
        batch.write_json(OUT / (job.id + ".json"), record)
        part.update(status=job.status, counts=record["request_counts"],
                    output_file=job.output_file_id, error_file=job.error_file_id)
        batch.write_json(STATE, state)
        print(part["path"], job.id, job.status, part["counts"], flush=True)
        if job.errors:
            print([e.code for e in job.errors.data])
        if job.status in provider.TERMINAL:
            with patch.object(batch, "OUT", OUT):
                for file_id in (job.output_file_id, job.error_file_id):
                    if file_id:
                        batch.download(api, file_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "submit", "status"])
    action = parser.parse_args().action
    if action == "check":
        for shard in inputs():
            print(shard["path"], len(shard["ids"]), shard["sha256"])
        return
    OUT.mkdir(mode=0o700, exist_ok=True)
    with (OUT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not STATE.exists() and action == "status":
            raise SystemExit("No submission state")
        state = json.loads(STATE.read_bytes()) if STATE.exists() else dict(index=INDEX_SHA, shards=inputs())
        if state["index"] != INDEX_SHA:
            raise ValueError("Unexpected submission state")
        opts = batch.protocol.sol_connection("openai", batch.protocol.SOL_ENDPOINT, False)
        with OpenAI(**opts, max_retries=0, timeout=600) as api:
            if action == "submit":
                planned = inputs()
                if len(planned) != len(state["shards"]) or any(
                        any(part[k] != value for k, value in plan.items())
                        for part, plan in zip(state["shards"], planned)):
                    raise ValueError("Batch plan mismatch")
                known = {part.get("file") for part in state["shards"]}
                for remote in api.files.list(purpose="batch", limit=100):
                    if remote.filename in PARTS and remote.id not in known:
                        raise RuntimeError(f"Inspect existing input {remote.id} before submission")
                batch.write_json(STATE, state)
                with patch.multiple(provider, BASE=m.OUT, STATE=STATE):
                    provider.submit(api, state)
            refresh(api, state)


if __name__ == "__main__":
    main()
