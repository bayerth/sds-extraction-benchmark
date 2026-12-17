"""Read-only live audit of R4 Qwen4 receipts and the serial worker lock."""
from collections import Counter
from decimal import Decimal
import fcntl
import json

import qwen4_run as run


def response_complete(reply):
    """A transport-level success can still contain an interrupted generation."""
    choices = reply.get("choices") or []
    return (len(choices) == 1 and not choices[0].get("error") and not reply.get("error")
            and choices[0].get("finish_reason") == "stop"
            and bool(((choices[0].get("message") or {}).get("content") or "").strip()))


def main():
    cases = run.inventory()["items"]
    folder = run.OUT
    lock = folder / ".lock"
    active = False
    if lock.exists():
        with lock.open() as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                active = True
    counts, reasoning, providers = Counter(), Counter(), Counter()
    spent = Decimal(0)
    for path in folder.glob("*.json"):
        try:
            row = json.loads(path.read_bytes())
        except FileNotFoundError:
            if active:
                continue
            raise
        if active and run.retryable(row):
            continue
        assert row["custom_id"] == path.stem and path.stem in cases
        assert row["index"] == run.INDEX and row["snapshot"] == run.SNAPSHOT
        spent += run.cost(row)
        reply = row["response"]
        if not response_complete(reply):
            print("Incomplete generation", row["custom_id"])
            continue
        providers[(reply["provider"], row["quantization"])] += 1
        counts[path.stem.split(".")[0]] += 1
        details = reply["usage"].get("completion_tokens_details") or {}
        reasoning[details.get("reasoning_tokens", "unreported")] += 1
    pending = list(folder.glob("*.pending"))
    history = run.rejected(folder, cases)
    failures = Counter(row["status"] for events in history.values() for _, row in events)
    print(f"Active lock: {active}, markers: {len(pending)}, verified: {sum(counts.values())}/660")
    print(f"USD {spent} / {run.LIMIT}, EUR {spent/run.RATE:.6f} at {run.RATE}")
    print(f"Archived HTTP errors: {dict(failures)}, additional budget held USD {run.reserved(history)}")
    print("Provider", dict(providers), "reasoning tokens", dict(reasoning))
    print("Arms", dict(counts))


if __name__ == "__main__":
    main()
