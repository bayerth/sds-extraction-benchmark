"""Resumable loopback-only LM Studio run on the frozen Qwen4 R4 inputs."""
import argparse
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import time

import requests
from dotenv import dotenv_values
if __package__:
    from . import qwen4_run as inputs
else:
    import qwen4_run as inputs

MODEL = "qwen4-35b-a3b"
ORIGIN = "http://127.0.0.1:1234"
OUT = inputs.BASE / "qwen4-local"
RAW = OUT / "receipts"
STATE = OUT / "state.json"
# The local model lacks a reasoning switch. Supply an empty, closed thinking block.
PREFILL = {"role": "assistant", "content": "<think>\n\n</think>\n\n"}
SETTINGS = dict(model=MODEL, temperature=0, seed=42, max_tokens=32768,
                reasoning_effort="none", stream=False)
LOAD = dict(model=MODEL, context_length=132096, echo_load_config=True,
            flash_attention=True, eval_batch_size=2048, num_experts=8, offload_kv_cache_to_gpu=True)
LMS = Path.home() / ".lmstudio/bin/lms"


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(message):
    print(now(), message, flush=True)


class LinkError(Exception):
    pass


def call(client, path, body=None, timeout=30):
    r = client.request("GET" if body is None else "POST", ORIGIN + path, json=body,
                       allow_redirects=False, timeout=(10, timeout))
    if r.status_code != 200:
        raise LinkError(f"{path} HTTP {r.status_code} {r.text[:250]}")
    value = r.json()
    if not isinstance(value, dict) or value.get("error"):
        raise LinkError(f"{path} returned an error or invalid object")
    return value


def catalog(client):
    models = call(client, "/api/v1/models").get("models") or []
    found = [m for m in models if m.get("key") == MODEL]
    if len(found) != 1:
        raise LinkError("Qwen4 missing or ambiguous in local catalog")
    model = found[0]
    inputs.require(model["quantization"]["name"] == "Q4_K_S" and model["capabilities"]["vision"]
                   and model["publisher"] == "unsloth" and model["format"] == "gguf",
                   "Unexpected local model, quantization or capabilities")
    return model


def ensure_model(client, reload_model=False):
    model = catalog(client)
    instances = model.get("loaded_instances", [])
    if instances:
        selected = [m for m in instances if m.get("id") == MODEL]
        inputs.require(len(selected) == 1, "Unexpected local instance ID")
        instance = selected[0]
        if reload_model or instance["config"]["context_length"] < 131072:
            log("Reloading only the selected Qwen4 instance")
            call(client, "/api/v1/models/unload", {"instance_id": MODEL}, 180)
            instances = []
    if not instances:
        log("Loading Qwen4 on the local server")
        call(client, "/api/v1/models/load", LOAD, 1200)
        model = catalog(client)
        selected = [m for m in model.get("loaded_instances", []) if m.get("id") == MODEL]
        if len(selected) != 1:
            raise LinkError("Model not ready after load")
        instance = selected[0]
    inputs.require(instance["config"]["context_length"] >= 131072, "Insufficient local context")
    meta = {key:model.get(key) for key in ("key","display_name","format","publisher","quantization",
                                          "architecture","size_bytes","capabilities","selected_variant")}
    return dict(meta, instance=instance, origin=ORIGIN)


def restart_listener():
    # Never stop an existing server or expose it beyond loopback.
    try:
        result = subprocess.run([str(LMS), "server", "start", "--port", "1234", "--bind", "127.0.0.1"],
                                timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log(f"LM Studio listener start exit={result.returncode}")
    except (OSError, subprocess.TimeoutExpired) as exc:
        log(f"Listener start failed: {type(exc).__name__}")


def session():
    token = os.environ.get("LMSTUDIO_TOKEN") or dotenv_values(inputs.ROOT/".env", interpolate=False).get("LMSTUDIO_TOKEN")
    inputs.require(token, "Missing local LM Studio token")
    client = requests.Session()
    client.trust_env = False
    client.headers["Authorization"] = "Bearer " + token
    return client


def verify_reply(reply):
    choices = reply.get("choices") or []
    if len(choices) != 1 or not choices[0].get("message"):
        raise LinkError("Missing completion")
    inputs.require(reply.get("model") == MODEL, "Unexpected response model")
    message = choices[0]["message"]
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise LinkError("No response content")
    details = (reply.get("usage") or {}).get("completion_tokens_details") or {}
    inputs.require(not details.get("reasoning_tokens") and not message.get("reasoning_content")
                   and not message.get("reasoning") and not message.get("reasoning_details")
                   and "<think>" not in content, "Reasoning detected despite effort none")


def completed(index):
    done = set()
    for path in RAW.glob("*.json"):
        row = json.loads(path.read_bytes())
        cid = path.stem
        inputs.require(cid in index["items"] and cid == row["custom_id"] and row["index"] == inputs.INDEX
                       and row["settings"] == SETTINGS and row["assistant_prefill"] == PREFILL
                       and row["status"] == 200 and row["provider"] == "lmstudio"
                       and row["runtime"]["quantization"]["name"] == "Q4_K_S", "Unexpected local receipt")
        verify_reply(row["response"])
        done.add(cid)
    return done


def state(phase, cid, count, **extra):
    inputs.atomic(STATE, dict(phase=phase, time=now(), custom_id=cid, completed=count, **extra))


def drive(index):
    done = completed(index)
    log(f"Local Qwen4 Q4_K_S, {len(done)}/660 recorded, reasoning_effort=none")
    state("starting", None, len(done))
    for cid, source in inputs.staged(index):
        if cid in done:
            continue
        attempt = 0
        while True:
            attempt += 1
            state("connecting", cid, len(done), attempt=attempt)
            phase = "inventory"
            try:
                with session() as client:
                    runtime = ensure_model(client, reload_model=False)
                    phase = "completion"
                    started = now()
                    state("running", cid, len(done), attempt=attempt)
                    start = time.monotonic()
                    reply = call(client, "/v1/chat/completions",
                                 dict(SETTINGS, messages=[*source["messages"], PREFILL]), 1800)
                    seconds = time.monotonic() - start
                    verify_reply(reply)
            except (requests.RequestException, LinkError, json.JSONDecodeError) as exc:
                delay = min(120, 10 * 2**min(4, attempt-1))
                detail = str(exc)[:320]
                log(f"Retry {cid} {phase} attempt={attempt} error={detail} wait={delay}s")
                state("retry", cid, len(done), attempt=attempt, error=detail, delay=delay)
                if phase == "inventory" and isinstance(exc, requests.ConnectionError) and attempt % 3 == 0:
                    restart_listener()
                if phase == "completion" and attempt % 3 == 0 and not isinstance(exc, requests.Timeout):
                    try:
                        with session() as recovery:
                            ensure_model(recovery, reload_model=True)
                    except (requests.RequestException, LinkError, json.JSONDecodeError) as failure:
                        log(f"Recovery failed: {type(failure).__name__}")
                time.sleep(delay)
                continue
            except RuntimeError:
                state("stopped", cid, len(done), attempt=attempt)
                if phase == "completion" and "reply" in locals():
                    inputs.atomic(OUT / f"unexpected-{time.time_ns()}.json", dict(custom_id=cid, response=reply))
                raise
            record = dict(custom_id=cid, index=inputs.INDEX, settings=SETTINGS, provider="lmstudio",
                          assistant_prefill=PREFILL,
                          runtime=runtime, started=started, ended=now(), seconds=seconds, attempts=attempt,
                          status=200, response=reply, refs=index["items"][cid])
            inputs.atomic(RAW / (cid + ".json"), record)
            done.add(cid)
            log(f"{len(done)}/660 {cid} {seconds:.1f}s attempts={attempt}")
            break
    inputs.require(completed(index) == set(index["items"]), "Incomplete local run")
    state("complete", None, len(done))
    log("All 660 local cases recorded and rechecked")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check","run"], default="check", nargs="?")
    action = parser.parse_args().action
    index = inputs.inventory()
    if action == "check":
        inputs.require(len(dict(inputs.staged(index))) == 660, "Incomplete inputs")
        print(f"Offline: 660 verified inputs, {len(completed(index))} local receipts")
        return
    OUT.mkdir(exist_ok=True, mode=0o700)
    RAW.mkdir(exist_ok=True, mode=0o700)
    with (OUT / ".lock").open("a") as lock, (inputs.BASE / ".local.lock").open("a") as local:
        for stream in (lock, local):
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        drive(index)


if __name__ == "__main__":
    main()
