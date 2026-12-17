"""Recover the one R4 Sol image request rejected with HTTP 503."""
import fcntl
import json
import time
from unittest.mock import patch

from openai import OpenAI
import sol_batch as sol

CID = "sol-images-cot.SDS_Gasoline_EN_Phillips.Identifiers"
STATE = sol.OUT / "retry.json"
FILE = sol.OUT / "sol-images-cot-phillips-identifiers-503.jsonl"


def prepare():
    original = json.loads(sol.STATE.read_bytes())["shards"][-1]
    expected = sol.inputs()[-1]
    assert original["batch"] == "public-record-000383"
    assert original["status"] == "completed" and original["counts"]["failed"] == 1
    failure, = sol.batch.read_jsonl(sol.OUT / "responses" / (original["error_file"] + ".jsonl"))
    assert failure["custom_id"] == CID and failure["response"]["status_code"] == 503
    assert "usage" not in failure["response"]["body"]
    successful = sol.batch.read_jsonl(sol.OUT / "responses" / (original["output_file"] + ".jsonl"))
    assert {r["custom_id"] for r in successful} == set(expected["ids"]) - {CID}
    with (sol.m.OUT / expected["path"]).open("rb") as stream:
        line, = [line for line in stream if json.loads(line)["custom_id"] == CID]
    if FILE.exists():
        assert FILE.read_bytes() == line
    else:
        FILE.write_bytes(line)
    spec = dict(path=str(FILE.relative_to(sol.m.OUT)), sha256=sol.m.runtime.sha(FILE), ids=[CID])
    if STATE.exists():
        data = json.loads(STATE.read_bytes())
        part, = data["shards"]
        assert all(part[k] == v for k,v in spec.items())
        return data
    return dict(original=original["batch"], shards=[spec])


if __name__ == "__main__":
    with (sol.OUT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = prepare()
        opts = sol.batch.protocol.sol_connection("openai", sol.batch.protocol.SOL_ENDPOINT, False)
        with OpenAI(**opts, max_retries=0, timeout=600) as api:
            with patch.multiple(sol.provider, BASE=sol.m.OUT, STATE=STATE):
                sol.provider.submit(api, state)
            with patch.object(sol, "STATE", STATE):
                while True:
                    sol.refresh(api, state)
                    if state["shards"][0]["status"] in sol.provider.TERMINAL:
                        break
                    time.sleep(60)
