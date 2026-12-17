"""One serial R4 run. Defaults to offline validation. Only start or an armed standby can submit requests."""
import argparse
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_DOWN
import fcntl
import json
import math
import os
import time

if __package__:
    from .carbon_run import BASE, HERE, ROOT, URL, atomic, digest, require
else:
    from carbon_run import BASE, HERE, ROOT, URL, atomic, digest, require

STAGE = BASE / "qwen4-inputs"
OUT = BASE / "qwen4-openrouter"
INDEX = "ff137c8c19ef966dcbd4fe1cdd63a439df1b2be1e7850093fbb5bd7467c2076a"
SNAPSHOT = "472b6a52894c97f3b59ab96d21b04cac28804c4fab0a2bba997579b7bc29f540"
MODEL = "qwen/qwen4-35b-a3b"
RATE = Decimal("1.0754")  # ECB 2026-12-14
LIMIT = (3 * RATE).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
RESERVE = Decimal("0.031")
MAX_RETRIES = 6
PRICE = dict(prompt=0.024, completion=0.144, request=0)
ROUTE = dict(only=["darkbloom/int4"], quantizations=["int4"], allow_fallbacks=False,
             require_parameters=True, max_price=PRICE)
SETTINGS = dict(model=MODEL, temperature=0, seed=42, max_completion_tokens=32768,
                reasoning={"effort": "none"}, provider=ROUTE)


CHUTES_SETTINGS = dict(SETTINGS, provider=dict(ROUTE, only=["chutes/fp4"], quantizations=["fp4"],
                       max_price=dict(prompt=0.029, completion=0.175, request=0)))
ROUTES = {"Darkbloom": (SETTINGS, "int4", RESERVE),
          "Chutes": (CHUTES_SETTINGS, "fp4", Decimal("0.037"))}
PRIMARY_ATTEMPTS = MAX_RETRIES + 1
BACKUP_ATTEMPTS = 3


def provider(record):
    for name, (settings, quantization, _) in ROUTES.items():
        if record["settings"] == settings and record["quantization"] == quantization:
            return name
    raise RuntimeError("Unexpected provider settings")


def next_provider(events):
    names = [provider(row) for _, row in sorted(events, key=lambda event: event[1]["started"])]
    require(names == ["Darkbloom"] * min(len(names), PRIMARY_ATTEMPTS)
            + ["Chutes"] * max(0, len(names) - PRIMARY_ATTEMPTS), "Unexpected provider order")
    require(len(names) < PRIMARY_ATTEMPTS + BACKUP_ATTEMPTS, "Provider retry limit reached")
    return "Darkbloom" if len(names) < PRIMARY_ATTEMPTS else "Chutes"


def verified(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, f"Changed input {path.name}")
    return json.loads(data)


def inventory():
    data = verified(HERE / "qwen4-endpoints.json", SNAPSHOT)["data"]
    for name, (settings, quantization, hold) in ROUTES.items():
        route = settings["provider"]
        endpoint, = (e for e in data["endpoints"] if e["tag"] == route["only"][0])
        require(data["id"] == MODEL and endpoint["provider_name"] == name
                and endpoint["quantization"] == quantization and not route["allow_fallbacks"]
                and route["only"] == [name.lower() + "/" + quantization]
                and route["quantizations"] == [quantization]
                and endpoint["max_completion_tokens"] >= settings["max_completion_tokens"],
                "Unexpected endpoint")
        rates = route["max_price"]
        bound = (Decimal(str(rates["prompt"])) * endpoint["context_length"] +
                 Decimal(str(rates["completion"])) * settings["max_completion_tokens"]) / 1_000_000
        require(bound <= hold and LIMIT == Decimal("3.22"), "Check budget")
    index = verified(STAGE / "index.json", INDEX)
    counts = Counter(cid.split(".")[0] for cid in index["items"])
    require(counts == {f"qwen4-{mode}-{kind}": 110 for mode in ("text","images")
                       for kind in ("zs", "ss", "cot")}, "Incomplete matrix")
    return index


def staged(index):
    messages = {key: verified(STAGE / (key+".json"), sha) for key, sha in index["files"].items()}
    # Check both modalities early while retaining the same 660 unique cells.
    for cid, refs in sorted(index["items"].items(), key=lambda pair: (
            pair[0].split(".")[1:], pair[1][0].split(".")[0] != "ZS", pair[1][1])):
        yield cid, dict(SETTINGS, messages=[messages[k] for k in refs])


def cost(record):
    reply = record["response"]
    name = provider(record)
    require(record["status"] == 200 and not reply.get("error") and reply.get("choices")
            and reply.get("model") == MODEL and reply.get("provider") == name,
            "Inspect API response or provider before continuing")
    usage = reply["usage"]
    value = Decimal(str(usage["cost"]))
    require(value.is_finite() and 0 <= value <= ROUTES[name][2], "Unverified charge")
    details = usage.get("completion_tokens_details") or {}
    message = reply["choices"][0]["message"]
    require(not details.get("reasoning_tokens") and not message.get("reasoning")
            and not message.get("reasoning_details") and "<think>" not in (message.get("content") or ""),
            "Unexpected reasoning")
    return value


def retryable(record):
    reply = record["response"]
    status = record["status"]
    if status not in (429, 500, 502, 503, 504) or set(reply) - {"error", "user_id"}:
        return False
    err = reply.get("error") or {}
    meta = err.get("metadata") or {}
    return (err.get("code") == status and meta.get("provider_name") == provider(record)
            and not any(k in part for part in (err, meta) for k in ("id", "usage", "choices", "cost"))
            and (status != 429 or meta.get("provider_error_code") == "rate_limit_exceeded"))


def archive_failure(folder, path, record, cases):
    cid = record["custom_id"]
    marker = path.with_suffix(".pending")
    require(cid in cases and cid == path.stem and record["index"] == INDEX
            and record["snapshot"] == SNAPSHOT and retryable(record), "Unexpected failure receipt")
    pending = json.loads(marker.read_bytes())
    require(pending["start"] == record["started"] and pending["index"] == INDEX
            and Decimal(pending["reserved_usd"]) == ROUTES[provider(record)][2],
            "Mismatch between marker and failure receipt")
    archive = folder / ("rate-limits" if record["status"] == 429 else "provider-errors")
    archive.mkdir(mode=0o700, exist_ok=True)
    target = archive / (cid + "." + digest(path.read_bytes()) + ".json")
    require(not target.exists(), "Duplicate failure receipt")
    path.rename(target)
    marker.rename(target.with_suffix(".pending"))


def rejected(folder, cases):
    history = {}
    for archive in ("rate-limits", "provider-errors"):
        for path in (folder / archive).glob("*.json"):
            raw = path.read_bytes()
            row = json.loads(raw)
            cid = row["custom_id"]
            require(cid in cases and path.stem == cid + "." + digest(raw)
                    and row["index"] == INDEX and row["snapshot"] == SNAPSHOT and retryable(row),
                    "Unexpected archived failure")
            history.setdefault(cid, []).append((path.stat().st_mtime, row))
    return history


def reserved(history):
    return sum((ROUTES[provider(row)][2] for events in history.values() for _, row in events), Decimal(0))


def progress(folder, cases):
    done = set()
    spent = Decimal(0)
    for path in folder.glob("*.json"):
        record = json.loads(path.read_bytes())
        cid = record["custom_id"]
        require(cid in cases and cid == path.stem and record["index"] == INDEX
                and record["snapshot"] == SNAPSHOT,
                "Unexpected receipt")
        spent += cost(record)
        done.add(cid)
    pending = [p.stem for p in folder.glob("*.pending") if p.stem not in done]
    require(not pending, f"Unconfirmed request, reconcile before resuming: {pending}")
    return done, spent


def route_event(folder, cid, phase, **fields):
    event = dict(timestamp=datetime.now().astimezone().isoformat(), custom_id=cid, phase=phase, **fields)
    with (folder / "provider-events.jsonl").open("a") as stream:
        print(json.dumps(event), file=stream)
        stream.flush()
        os.fsync(stream.fileno())


def attempt(folder, cid, body, post, events=()):
    name = next_provider(events)
    settings, quantization, hold = ROUTES[name]
    request = dict(settings, messages=body["messages"])
    marker = folder / (cid + ".pending")
    started = datetime.now().astimezone().isoformat()
    with marker.open("x") as stream:
        json.dump(dict(start=started, reserved_usd=str(hold), provider=name, index=INDEX), stream)
        stream.flush()
        os.fsync(stream.fileno())
    if name == "Chutes":
        route_event(folder, cid, "fallback_request", primary="darkbloom/int4", requested="chutes/fp4",
                    failures=[row["status"] for _, row in sorted(events, key=lambda pair: pair[0])],
                    started=started, reserve_usd=str(hold))
    start = time.monotonic()
    result = post(request)
    record = dict(custom_id=cid, index=INDEX, started=started, seconds=time.monotonic()-start,
                  status=result.status_code, response=result.json(), settings=settings,
                  snapshot=SNAPSHOT, quantization=quantization, limit_usd=str(LIMIT),
                  retry_after=getattr(result, "headers", {}).get("Retry-After"))
    atomic(folder / (cid+".json"), record)
    if name == "Chutes":
        reply = record["response"]
        route_event(folder, cid, "fallback_response", status=record["status"], started=started,
                    reported_provider=reply.get("provider"), requested_quantization=quantization,
                    generation_id=reply.get("id"), cost_usd=(reply.get("usage") or {}).get("cost"))
    return record


def process(folder, cases, items, post):
    # Reconcile a recorded rejection from an interrupted or older worker under the lock.
    for marker in folder.glob("*.pending"):
        path = marker.with_suffix(".json")
        if path.exists():
            record = json.loads(path.read_bytes())
            if retryable(record):
                archive_failure(folder, path, record, cases)
    done, spent = progress(folder, cases)
    history = rejected(folder, cases)
    held = reserved(history)
    print(f"Resume {len(done)}/{len(cases)} USD {spent}, held USD {held}", flush=True)
    for cid, body in items:
        if cid in done:
            continue
        limits = history.get(cid, [])
        while True:
            name = next_provider(limits)
            hold = ROUTES[name][2]
            require(cid in cases and spent + held + hold <= LIMIT, "Budget stop before next request")
            if limits:
                n = len(limits)
                timestamp, last = max(limits, key=lambda pair: pair[0])
                meta = last["response"]["error"]["metadata"]
                if name != provider(last):
                    delay = 0  # The failed provider's delay does not apply to a different endpoint.
                else:
                    delay = max(min(300, 15 * 2**(n-1)), float(last.get("retry_after") or 0),
                            float(meta.get("retry_after_seconds") or 0))
                wait = max(0, math.ceil(timestamp + delay - time.time()))
                print(f"{provider(last)} HTTP {last['status']} {cid} retry {n} via {name} in {wait}s, held USD {held}", flush=True)
                if wait:
                    time.sleep(wait)
            record = attempt(folder, cid, body, post, limits)
            if not retryable(record):
                break
            archive_failure(folder, folder / (cid+".json"), record, cases)
            limits.append((time.time(), record))
            held += hold
        if record["status"] != 200:
            raise RuntimeError(f"OpenRouter HTTP {record['status']} for {cid}, inspect saved receipt")
        spent += cost(record)
        (folder / (cid + ".pending")).unlink()
        done.add(cid)
        print(f"{len(done)}/{len(cases)} USD {spent} / {LIMIT} {cid} {name}/{record['quantization']}", flush=True)
    require(done == set(cases), "Incomplete run")


def standby_needed(folder, cases):
    done, _ = progress(folder, cases)
    if done == set(cases):
        return False
    history = rejected(folder, cases)
    return any(cid not in done and next_provider(events) == "Chutes"
               for cid, events in history.items())


def start(index, standby=False):
    import requests
    from dotenv import dotenv_values
    key = os.getenv("OPENROUTER_API_KEY") or dotenv_values(ROOT/".env", interpolate=False).get("OPENROUTER_API_KEY")
    require(key, "Missing OpenRouter API key")
    OUT.mkdir(mode=0o700, exist_ok=True)
    with (OUT/".lock").open("a") as lock, requests.Session() as session:
        if standby:
            print("Standby waiting for exclusive worker lock. No parallel inference.", flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not standby_needed(OUT, index["items"]):
                print("No exhausted Darkbloom case. Standby exiting.", flush=True)
                return
            print("Darkbloom retry limit confirmed. Resuming with case-specific fallback.", flush=True)
        else:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        session.headers.update(Authorization="Bearer " + key)
        def post(body):
            return session.post(URL, json=body, allow_redirects=False, timeout=(30,1800))
        process(OUT, index["items"], staged(index), post)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check","status","start","standby"], default="check", nargs="?")
    action = parser.parse_args().action
    index = inventory()
    if action == "check":
        require(len(dict(staged(index))) == 660, "Incomplete inputs")
    if action in ("start", "standby"):
        start(index, standby=action == "standby")
    else:
        done, spent = progress(OUT, index["items"])
        print(f"Qwen4 {len(done)}/660 recorded. USD {spent} / {LIMIT}")
