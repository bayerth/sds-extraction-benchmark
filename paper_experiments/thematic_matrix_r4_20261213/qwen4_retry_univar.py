"""One authorized replacement of the interrupted Univar response. Offline by default."""
import argparse
import fcntl
import json
import os

from dotenv import dotenv_values
import requests

import qwen4_run as run
from qwen4_status import response_complete

CASE = "qwen4-text-ss.SDS_SULFURIC_EN_Univar.Identifiers"
ORIGINAL = "a4809954fbc7e477eeb65d9009234dc59f418f40662568b7cc9c9f6bd17d7f36"
TARGET = run.OUT / (CASE + ".json")
RETRY = run.OUT / "univar-retry-20261215"


def execute(submit):
    index = run.inventory()
    cases = index["items"]
    done, billed = run.progress(run.OUT, cases)
    run.require(done == set(cases) and not list(run.OUT.glob("*.pending")), "Unexpected queue")
    broken = [cid for cid in cases if not response_complete(
        json.loads((run.OUT / (cid + ".json")).read_bytes())["response"])]
    run.require(broken == [CASE], "Expected exactly the original Univar failure")
    old = run.verified(TARGET, ORIGINAL)
    run.require(old["response"]["choices"][0]["error"]["code"] == 502 and run.cost(old)==0,
                "Unexpected original response")
    held = run.reserved(run.rejected(run.OUT, cases))
    run.require(billed + held + run.RESERVE <= run.LIMIT, "Budget exhausted")
    source, = (body for cid,body in run.staged(index) if cid == CASE)
    run.require(old["settings"] == run.SETTINGS and source == dict(old["settings"], messages=source["messages"])
                and isinstance(source["messages"][1]["content"],str), "Unexpected request")
    print(CASE, "USD", billed, "held", held, "reserve", run.RESERVE, "limit",run.LIMIT,flush=True)
    if not submit:
        return
    token = os.getenv("OPENROUTER_API_KEY") or dotenv_values(run.ROOT / ".env", interpolate=False).get("OPENROUTER_API_KEY")
    run.require(token, "Missing key")
    RETRY.mkdir(mode=0o700, exist_ok=False)
    archive = RETRY / "original.json"
    with archive.open("xb") as stream:
        stream.write(TARGET.read_bytes())
        stream.flush()
        os.fsync(stream.fileno())
    run.verified(archive, ORIGINAL)
    with requests.Session() as client:
        client.headers.update(Authorization="Bearer " + token)
        def post(body):
            run.require(body == source, "Request drift")
            return client.post(run.URL, json=body, allow_redirects=False, timeout=(30,1800))
        result = run.attempt(RETRY, CASE, source, post)
    charge = run.cost(result)
    run.require(response_complete(result["response"]), "Incomplete retry, preserved separately")
    run.require(result["response"]["id"] != old["response"]["id"], "Duplicate generation")
    run.verified(TARGET, ORIGINAL)
    run.atomic(TARGET, result)
    run.require(TARGET.read_bytes() == (RETRY / TARGET.name).read_bytes(), "Receipt mismatch")
    (RETRY / (CASE + ".pending")).rename(RETRY / "submitted.marker")
    print("Verified", result["started"],result["response"]["provider"], result["quantization"],
          result["response"]["usage"],"total USD",billed+charge)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submit", action="store_true")
    args = parser.parse_args()
    with (run.OUT/".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        execute(args.submit)
