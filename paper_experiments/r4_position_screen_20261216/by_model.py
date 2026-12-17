"""Descriptive model comparisons for Supplement S11. Run next to analyze.py."""
from collections import Counter
import numpy as np

from analyze import OUT, read, save, summarize

MODELS = ["E4B", "31B", "Qwen4 lokal", "Sol", "Carbon"]
METRICS = ["low_pp", "fact_pp", "recall_pp"]


def fit(rows, anchor):
    # Separate SDS and theme intercepts in each mode, one shared slope.
    # Each row has equal weight because each cell has all three prompts.
    columns = []
    for mode in sorted({r["mode"] for r in rows}):
        for key in ["doc", "theme"]:
            labels = sorted({r[key] for r in rows})
            for label in labels[int(key == "theme"):]:
                columns.append([r["mode"] == mode and r[key] == label for r in rows])
    columns.append([r[anchor] >= 1 / 3 for r in rows])
    design = np.array(columns, dtype=float).T
    outcomes = [[100 * (r["fact"] < 50), r["fact"], 100 * r["tp"] / (r["tp"] + r["fn"])]
                for r in rows]
    coefs, _, rank, _ = np.linalg.lstsq(design, outcomes, rcond=None)
    assert rank == len(columns)
    return dict(zip(METRICS, coefs[-1]))


def main():
    rows = read(OUT / "cases.csv")
    for row in rows:
        for field in ("fact", "tp", "fn", "start", "midpoint"):
            row[field] = float(row[field])
        assert 0 <= row["start"] <= row["midpoint"] < 2 / 3
    keys = [(r["doc"], r["theme"], r["mode"], r["strategy"]) for r in rows]
    assert len(set(keys)) == 600
    assert Counter(zip(keys, (r["model"] for r in rows))) == Counter(
        (k, m) for k in set(keys) for m in MODELS)
    docs = sorted({r["doc"] for r in rows})
    groups, estimates = [], []
    for model in MODELS:
        sample = [r for r in rows if r["model"] == model]
        for anchor in ("midpoint", "start"):
            for group in ["all", "excluding_9", "Text", "Images", *docs]:
                subset = [r for r in sample if group in ("all", r["mode"], r["doc"])
                          or (group == "excluding_9" and r["section"] != "9")]
                for third in (1, 2):
                    part = [r for r in subset if 1 + int(3 * r[anchor]) == third]
                    groups.append(dict(model=model, anchor=anchor, group=group, third=third,
                                       **(summarize(part) if part else dict(n=0, low=0))))
            for omit in ["", *docs]:
                part = [r for r in sample if r["doc"] != omit]
                estimates.append(dict(model=model, anchor=anchor, omitted=omit, **fit(part, anchor)))
    for ref in read(OUT / "adjusted.csv"):
        match = [r for r in estimates if (r["anchor"], r["omitted"]) == (ref["anchor"], ref["omitted"])]
        assert len(match) == 5
        for metric in METRICS:
            assert abs(np.mean([r[metric] for r in match]) - float(ref[metric])) < 1e-10
    save("model_groups.csv", groups)
    save("model_adjusted.csv", estimates)


if __name__ == "__main__":
    main()
