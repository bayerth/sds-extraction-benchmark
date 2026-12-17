"""Local Qwen4 Low replication using the model's own load-time template."""
import fcntl
import json
import sys
import time

if __package__:
    from . import qwen4_local as q
else:
    import qwen4_local as q

inputs = q.inputs
OUT = inputs.BASE / "qwen4-low-660-20261215"
RAW = OUT / "receipts"
BASE_SHA = "5a04611ba9947563fcf16ff10ae6734182d130b997e00e0ead63812fdcc3ba79"
BASE = inputs.verified(OUT / "template.json", BASE_SHA)
original = BASE["jinjaPromptTemplate"]["template"]
variable = "reasoning_effort | default(none)"
inputs.require(original.count(variable) == 1, "Template mismatch")
LOW = original.replace(variable, "'low'")
TEMPLATE = dict(type="jinja", template=LOW, stop_strings=BASE["stopStrings"])
LOAD = dict(q.LOAD, prompt_template=TEMPLATE)
SETTINGS = {k:v for k,v in q.SETTINGS.items() if k != "reasoning_effort"}


def load_low(client):
    inputs.require(not q.catalog(client)["loaded_instances"], "Qwen is already loaded")
    result = q.call(client, "/api/v1/models/load", LOAD, 1200)
    inputs.atomic(OUT / "loaded.json", result)
    print(result.keys(), flush=True)


import base64
from pathlib import Path
import requests

PREFIX = "<|im_start|>system\nReasoning effort is set to low.<|im_end|>\n"
SUFFIX = "<|im_start|>assistant\n<think>"
HASH = inputs.digest(LOW.encode())
STATE = OUT / "state.json"


def verify_render(rendered):
    inputs.require(rendered.startswith(PREFIX) and rendered.endswith(SUFFIX)
                   and rendered.count("Reasoning effort is set to ") == 1, "Low not confirmed")
    return dict(prefix=PREFIX, suffix=SUFFIX, sha256=inputs.digest(rendered.encode()))


def preflight(client, model, index):
    import lmstudio as lms

    checks = {}
    for cid, source in inputs.staged(index):
        system, user = (part["content"] for part in source["messages"])
        chat = lms.Chat(system)
        images = []
        if isinstance(user, list):
            images = [client.prepare_image(base64.b64decode(x["image_url"]["url"].split(",")[1]),
                                           name=f"page{i}.jpg") for i,x in enumerate(user[1:])]
            chat.add_user_message(user[0]["text"], images=images)
        else:
            chat.add_user_message(user)
        checks[cid] = dict(verify_render(model.apply_prompt_template(chat)), pages=len(images))
        if {c.split("-")[1] for c in checks} == {"text","images"}:
            break
    inputs.require(any(v["pages"] for v in checks.values()) and any(not v["pages"] for v in checks.values()),
                   "Missing modality check")
    inputs.atomic(OUT / "preflight.json", dict(checked=q.now(), inputs=inputs.INDEX, template=HASH, checks=checks))
    q.log(f"Low verified before generation on {list(checks)}")


def verify(row, index, cid):
    inputs.require(row["custom_id"] == cid and row["index"] == inputs.INDEX
                   and row["refs"] == index["items"][cid] and row["settings"] == SETTINGS
                   and row["template_sha256"] == HASH and row["assistant_prefill"] is None
                   and row["reasoning_effort"] == "low" and row["guard"]["suffix"] == SUFFIX
                   and row["guard"]["prefix"] == PREFIX and row["guard"] == row["guard_after"]
                   and row["response"]["model"] == q.MODEL and row["status"] == 200,
                   f"Unverified case {cid}")
    choice, = row["response"]["choices"]
    inputs.require(choice["finish_reason"] == "stop" and (choice["message"].get("content") or "").strip(),
                   f"Incomplete response {cid}")
    # Effort is checked by the template guards. A direct answer can use zero tokens of reasoning.
    tokens = row["response"]["usage"]["completion_tokens_details"]["reasoning_tokens"]
    inputs.require(type(tokens) is int and tokens >= 0, f"Invalid reasoning count for {cid}")


def completed(index):
    done = set()
    for path in RAW.glob("*.json"):
        verify(json.loads(path.read_bytes()), index, path.stem)
        done.add(path.stem)
    return done


def state(phase, count, cid=None, **extra):
    inputs.atomic(STATE, dict(time=q.now(), phase=phase, completed=count, custom_id=cid, **extra))


def drive(index, done, attempts):
    import lmstudio as lms

    with q.session() as http:
        if not q.catalog(http)["loaded_instances"]:
            load_low(http)
        runtime = q.catalog(http)
        instance, = runtime["loaded_instances"]
        inputs.require(instance["id"] == q.MODEL and instance["config"]["context_length"] == 132096
                       and instance["config"]["num_experts"] == 8 and instance["engine"] == "llama.cpp",
                       "Unexpected Qwen runtime")
        token = http.headers["Authorization"].split()[1]
        with lms.Client("127.0.0.1:1234", api_token=token) as client:
            model = client.llm.model(q.MODEL)
            def guard():
                return verify_render(model.apply_prompt_template("SDS effort check"))
            guard()
            preflight(client, model, index)
            for cid, source in inputs.staged(index):
                if cid in done:
                    continue
                before = guard()
                attempts[cid] = attempts.get(cid, 0) + 1
                started = q.now()
                state("running", len(done), cid, attempt=attempts[cid])
                start = time.monotonic()
                reply = q.call(http, "/v1/chat/completions", dict(SETTINGS, messages=source["messages"]), 1800)
                seconds = time.monotonic() - start
                row = dict(custom_id=cid, index=inputs.INDEX, refs=index["items"][cid],
                           settings=SETTINGS, provider="lmstudio", assistant_prefill=None,
                           reasoning_effort="low", template_sha256=HASH, guard=before, guard_after=guard(),
                           runtime=dict(instance=instance, key=q.MODEL, quantization=runtime["quantization"]),
                           started=started, ended=q.now(), seconds=seconds, attempts=attempts[cid],
                           status=200, response=reply)
                try:
                    verify(row, index, cid)
                except Exception:
                    inputs.atomic(OUT / f"unexpected-{time.time_ns()}.json", row)
                    raise
                inputs.atomic(RAW / (cid + ".json"), row)
                done.add(cid)
                q.log(f"{len(done)}/660 {cid} reasoning={reply['usage']['completion_tokens_details']['reasoning_tokens']}")


def run():
    sys.path.append(str(OUT / "sdk"))
    import lmstudio as lms

    index = inputs.inventory()
    RAW.mkdir(exist_ok=True, mode=0o700)
    with (OUT / ".lock").open("a") as lock, (inputs.BASE / ".local.lock").open("a") as local:
        for stream in (lock, local):
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        done = completed(index)
        state("starting", len(done))
        attempts = {}
        delay = 15
        while len(done) < 660:
            try:
                drive(index, done, attempts)
            except (requests.RequestException, q.LinkError, ConnectionError, TimeoutError, lms.LMStudioError) as exc:
                if isinstance(exc, q.LinkError) and any(f"HTTP {n}" in str(exc) for n in (400,401,403,422)):
                    raise
                state("retry", len(done), error=type(exc).__name__, delay=delay)
                q.log(f"{type(exc).__name__} retry in {delay}s")
                time.sleep(delay)
                delay = min(delay * 2, 180)
        inputs.require(completed(index) == set(index["items"]), "Incomplete results")
        state("complete", 660)
        q.log("All 660 verified Low receipts saved")


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    else:
        index = inputs.inventory()
        print(f"{len(completed(index))}/660 verified Low receipts")
        if STATE.exists():
            print(STATE.read_text())
