"""Fit one model at a time and preserve the original 31B outputs for comparison."""
from statistics import mean

import numpy as np


METRICS = ["low_pp", "fact_pp", "recall_pp"]


def fit(rows, anchor):
    # Separate SDS and theme intercepts in each mode, one shared slope.
    # Each row has equal weight because each cell has the same number of prompts.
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


MODES = ("Text", "Images")
PROMPTS = ("ZS", "SS", "CoT")


def key(r):
    return r["doc"], r["theme"], r["mode"], r["strategy"]


def partition(rows, anchor):
    # The character and page coordinates can assign different thirds to one target.
    positions = {}
    for r in rows:
        k = key(r)[:3]
        point = positions.setdefault(k, r[anchor])
        assert point == r[anchor]
    return [r for r in rows if len({positions[r["doc"], r["theme"], m] >= 1 / 3
                                    for m in MODES}) == 1]


def build(screen, directory, read, save, summarize, table, model="31B"):
    rows = [r for r in screen if r["model"] == model]
    docs = sorted({r["doc"] for r in rows})
    assert len(rows) == len({key(r) for r in rows}) == 600
    reference = {(r["anchor"], r["omitted"]): r for r in read(directory / "position_model_adjusted.csv")
                 if r["model"] == model}
    raw, estimates, contrasts = [], [], []
    for anchor in ("midpoint", "start"):
        matched = partition(rows, anchor)
        for selection, sample in [("all", rows), ("same_third", matched)]:
            for prompt in ("all", *PROMPTS):
                subset = [r for r in sample if prompt in ("all", r["strategy"])]
                context = dict(anchor=anchor, selection=selection, prompt=prompt)
                for mode in MODES:
                    for doc in ["", *docs]:
                        for third in (1, 2):
                            part = [r for r in subset if r["mode"] == mode and (not doc or r["doc"] == doc)
                                    and int(3*r[anchor]) + 1 == third]
                            stats = summarize(part) if part else dict(n=0, low=0)
                            raw.append(dict(**context, mode=mode, doc=doc, third=third, **stats))
                for omit in ["", *docs]:
                    part = [r for r in subset if r["doc"] != omit]
                    slopes = {}
                    for mode in (*MODES, "both"):
                        group = [r for r in part if mode in ("both", r["mode"])]
                        slopes[mode] = fit(group, anchor)
                        estimates.append(dict(**context, omitted=omit, mode=mode, n=len(group), **slopes[mode]))
                    diff = {k: slopes["Images"][k] - slopes["Text"][k] for k in METRICS}
                    contrasts.append(dict(**context, omitted=omit, **diff))
                    if selection == "all" and prompt == "all":
                        for k in METRICS:
                            assert abs(slopes["both"][k] - float(reference[anchor, omit][k])) < 1e-10
                    if selection == "same_third":
                        for k in METRICS:
                            assert abs(slopes["both"][k] - mean(slopes[m][k] for m in MODES)) < 1e-10
    if model == "31B":
        save("31b_position_groups.csv", raw)
        save("31b_position_adjusted.csv", estimates)
        save("31b_position_images_minus_text.csv", contrasts)
        render_tables(raw, estimates, contrasts, table)
    return raw, estimates, contrasts


def render_tables(raw, estimates, contrasts, table):
    def signed(value):
        return f"${value:+.2f}$"

    def span(values):
        assert len(values) == 10
        return [signed(min(values)), signed(max(values))]

    observed = {(r["mode"], r["prompt"], r["third"]): r for r in raw
                if r["anchor"] == "midpoint" and r["selection"] == "all" and not r["doc"]}
    estimates_by_mode = {(r["anchor"], r["selection"], r["prompt"], r["mode"]): r["fact_pp"]
                         for r in estimates if not r["omitted"]}
    gaps = {(r["anchor"], r["selection"], r["prompt"]): r["fact_pp"]
            for r in contrasts if not r["omitted"]}
    counts, changes, sensitivity = [], [], []
    labels = {"ZS": "ZS", "SS": "SS", "CoT": "ZS+CoT", "all": "All"}
    for mode in MODES:
        for prompt, label in labels.items():
            row = [mode if prompt == "ZS" else "", label]
            for third in (1, 2):
                r = observed[mode, prompt, third]
                row.extend([f"{r['low']}/{r['n']}", f"{r['low_pct']:.2f}", f"{r['mean_f1']:.2f}"])
            if mode == "Images" and prompt == "ZS":
                row[0] = r"\midrule " + mode
            counts.append(row)
    for prompt, label in labels.items():
        row = [label]
        for anchor in ("midpoint", "start"):
            row += [signed(estimates_by_mode[anchor, "all", prompt, m]) for m in MODES]
            row.append(signed(gaps[anchor, "all", prompt]))
        changes.append(row)
        row = [label]
        for mode in MODES:
            values = [r["fact_pp"] for r in estimates if r["anchor"] == "midpoint"
                      and r["selection"] == "all" and r["omitted"]
                      and r["mode"] == mode and r["prompt"] == prompt]
            row += span(values)
        row += [signed(estimates_by_mode["midpoint", "same_third", prompt, m]) for m in MODES]
        row.append(signed(gaps["midpoint", "same_third", prompt]))
        sensitivity.append(row)
    table("31b-observed", counts)
    table("31b-estimates", changes)
    table("31b-sensitivity", sensitivity)
