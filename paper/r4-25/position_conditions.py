"""Build S13 tables and evidence for the five input and prompt comparisons."""
from itertools import product
from statistics import mean

from position_31b import MODES, PROMPTS, build as collect_model

MODELS = ["E4B", "31B", "Qwen4 lokal", "Sol", "Carbon"]
ANCHORS = ("midpoint", "start")
STRATEGIES = (*PROMPTS, "all")


def comparison(docs, estimates, gaps):
    values = {(r["model"], r["prompt"], r["anchor"], r["selection"], r["omitted"],
               r.get("mode", "gap")): r["fact_pp"] for r in estimates + gaps}
    output = []
    for model, prompt in product(MODELS, STRATEGIES):
        row = dict(model=model, prompt=prompt)
        for mode in (*MODES, "gap"):
            field = mode.lower()
            for anchor in ANCHORS:
                for selection in ("all", "same_third"):
                    prefix = model, prompt, anchor, selection
                    point = values[prefix + ("", mode)]
                    omissions = [values[prefix + (d, mode)] for d in docs]
                    base = f"{field}_{anchor}_{selection}"
                    row[base] = point
                    row[base + "_min"] = min(omissions)
                    row[base + "_max"] = max(omissions)
                    if prompt == "all":
                        separate = [values[model, p, anchor, selection, "", mode] for p in PROMPTS]
                        assert abs(point - mean(separate)) < 1e-10
        output.append(row)
    return output


def build(screen, directory, read, save, summarize, table):
    raw, estimates, gaps = [], [], []
    for model in MODELS:
        result = collect_model(screen, directory, read, save, summarize, table, model=model)
        for group, records in zip((raw, estimates, gaps), result, strict=True):
            group.extend(dict(model=model, **r) for r in records)
    for name, records in [("groups", raw), ("adjusted", estimates), ("images_minus_text", gaps)]:
        save("all_position_" + name + ".csv", records)
    docs = sorted({r["doc"] for r in screen})
    summary = comparison(docs, estimates, gaps)
    save("all_position_comparison.csv", summary)
    render_tables(raw, summary, table)


def render_tables(raw, summary, table):
    def signed(value):
        return f"${value:+.2f}$"

    def values(row, fields):
        return [signed(row[k]) for k in fields]

    def block(label, index):
        return (r"\midrule " if index else "") + label

    observed = {(r["model"], r["mode"], r["prompt"], r["third"]): r
                for r in raw if not r["doc"] and r["anchor"] == "midpoint" and r["selection"] == "all"}
    lookup = {(r["model"], r["prompt"]): r for r in summary}
    labels = {"CoT": "ZS+CoT", "all": "All"}
    raw_rows, changes, means, sensitivity, ss = [], [], [], [], []
    effects = [m + "_" + a + "_all" for a in ANCHORS for m in ("text", "images", "gap")]
    checks = [m + "_midpoint_all_" + edge for m in ("text", "images") for edge in ("min", "max")]
    checks += [m + "_midpoint_same_third" for m in ("text", "images", "gap")]
    four_gaps = ["gap_midpoint_all", "gap_start_all", "gap_midpoint_same_third", "gap_start_same_third"]
    for i, model in enumerate(("Carbon", "Sol", "31B", "Qwen4 lokal", "E4B")):
        name = "Qwen4" if model == "Qwen4 lokal" else model
        for mode, prompt in product(MODES, STRATEGIES):
            label = labels.get(prompt, prompt)
            left = block(name, i) if mode == "Text" and prompt == "ZS" else ""
            row = [left, mode if prompt == "ZS" else "", label]
            for third in (1, 2):
                r = observed[model, mode, prompt, third]
                row.extend([f"{r['low']}/{r['n']}", f"{r['low_pct']:.2f}", f"{r['mean_f1']:.2f}"])
            raw_rows.append(row)
        for prompt in STRATEGIES:
            left = [block(name, i) if prompt == "ZS" else "", labels.get(prompt, prompt)]
            changes.append(left + values(lookup[model, prompt], effects))
            sensitivity.append(left + values(lookup[model, prompt], checks))
        ss.append([name] + values(lookup[model, "SS"], four_gaps +
                                  ["gap_midpoint_all_min", "gap_midpoint_all_max"]))
    for prompt in STRATEGIES:
        columns = ["text_midpoint_all", "images_midpoint_all", *four_gaps]
        means.append([labels.get(prompt, prompt)] +
                     [signed(mean(lookup[m, prompt][k] for m in MODELS)) for k in columns])
    table("conditions-observed", raw_rows)
    table("conditions-adjusted", changes)
    table("conditions-means", means)
    table("conditions-sensitivity", sensitivity)
    table("conditions-ss", ss)
