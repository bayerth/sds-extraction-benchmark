"""Repeat Supplement S13 for every model, with shared targets and SDS omissions."""
from itertools import product
from statistics import mean

from analyze import OUT, SCORES, SECTIONS, read, save, summarize
from by_input_prompt_31b import MODES, PROMPTS, key, partition
from by_model import fit, METRICS, MODELS

LABELS = {"Qwen4 lokal": "Qwen4 Low", "CoT": "ZS+CoT", "all": "All"}
ANCHORS = ("midpoint", "start")
STRATEGIES = (*PROMPTS, "all")


def verify_cases(rows):
    docs = sorted({r["doc"] for r in rows})
    assert len(docs) == 10
    ledger = {(r["model"], *key(r)): r for r in read(SCORES)
              if r["model"] in MODELS and r["theme"] in SECTIONS}
    assert set(ledger) == set(product(MODELS, docs, SECTIONS, MODES, PROMPTS))
    assert len(rows) == len({(r["model"], *key(r)) for r in rows}) == len(ledger)
    positions = {}
    for r in rows:
        ref = ledger[r["model"], *key(r)]
        for field in ("fact", "tp", "fn", *ANCHORS):
            r[field] = float(r[field])
        for field in ("fact", "tp", "fn"):
            assert r[field] == float(ref[field])
        assert 0 <= r["start"] <= r["midpoint"] < 2 / 3
        pair = r["midpoint"], r["start"]
        previous = positions.setdefault(key(r)[:3], pair)
        assert previous == pair
    return docs


def collect(rows, docs):
    raw, estimates, gaps = [], [], []
    pooled = {(r["model"], r["anchor"], r["omitted"]): r for r in read(OUT / "model_adjusted.csv")}
    for model, anchor in product(MODELS, ANCHORS):
        sample = [r for r in rows if r["model"] == model]
        shared = partition(sample, anchor)
        assert len(shared) == 6 * (95 if anchor == "midpoint" else 94)
        for selection, selected in [("all", sample), ("same_third", shared)]:
            for prompt in ("all", *PROMPTS):
                subset = [r for r in selected if prompt in ("all", r["strategy"])]
                context = dict(model=model, anchor=anchor, selection=selection, prompt=prompt)
                for mode, doc, third in product(MODES, ["", *docs], (1, 2)):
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
                    gaps.append(dict(**context, omitted=omit, **{
                        k: slopes["Images"][k] - slopes["Text"][k] for k in METRICS}))
                    for k in METRICS:
                        if selection == "all" and prompt == "all":
                            assert abs(slopes["both"][k] - float(pooled[model, anchor, omit][k])) < 1e-10
                        if selection == "same_third":
                            assert abs(slopes["both"][k] - mean(slopes[m][k] for m in MODES)) < 1e-10
    return raw, estimates, gaps


def verify_31b(records, name):
    previous = read(OUT / ("31b_position_" + name + ".csv"))
    current = [r for r in records if r["model"] == "31B"]
    for row, ref in zip(current, previous, strict=True):
        for field, value in ref.items():
            current_value = row.get(field, "")
            assert str(current_value) == value or abs(float(current_value) - float(value)) < 1e-10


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


def main():
    rows = read(OUT / "cases.csv")
    docs = verify_cases(rows)
    raw, estimates, gaps = collect(rows, docs)
    for name, records in [("groups", raw), ("adjusted", estimates), ("images_minus_text", gaps)]:
        verify_31b(records, name)
        save("all_position_" + name + ".csv", records)
        print(name, len(records))
    summary = comparison(docs, estimates, gaps)
    save("all_position_comparison.csv", summary)
    report(summary, raw)


def report(summary, raw):
    lines = ["# Source position across five models", "",
             "All 3,000 scored cases use the same ten SDSs and ten themes. The storage-class task is excluded. "
             "Each model has 100 targets per input and prompt. Qwen4 uses local reasoning Low. "
             "ZS+CoT denotes the explicit stepwise prompt. See the [S11 and S13 analysis](README.md) for the design.", "",
             "## Comparing the position contrasts", "",
             "All differences are middle minus first third in percentage points, adjusted separately for SDS and theme. "
             "Negative values indicate lower scores in the middle. Gap is the image difference minus the text difference, "
             "computed before rounding. It measures a change in the position contrast, not the overall benefit of images. "
             "The All rows combine the three prompts within each input.", ""]
    def label(value):
        return LABELS.get(value, value)

    def header(names):
        lines.extend(["| Model | Prompt | " + " | ".join(names) + " |",
                      "| --- | --- |" + " ---: |" * len(names)])

    def add(r, fields):
        lines.append("| " + " | ".join([label(r["model"]), label(r["prompt"]), *fields]) + " |")

    def adjusted(selection, names):
        header(names)
        for r in summary:
            add(r, [f"{r[f'{mode}_{anchor}_{selection}']:+.2f}"
                    for anchor in ANCHORS for mode in ("text", "images", "gap")])

    lines.extend(["### Equal-weight means across the five models", "",
                  "The last two columns repeat the gap only for targets that both modes place in the same third. "
                  "These subsets differ for section midpoints and starts. All entries are percentage points.", "",
                  "| Prompt | Text midpoint | Images midpoint | Gap midpoint | Gap start | Matched gap midpoint | Matched gap start |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for prompt in STRATEGIES:
        subset = [r for r in summary if r["prompt"] == prompt]
        fields = ["text_midpoint_all", "images_midpoint_all", "gap_midpoint_all", "gap_start_all",
                  "gap_midpoint_same_third", "gap_start_same_third"]
        lines.append("| " + label(prompt) + " | " +
                     " | ".join(f"{mean(r[k] for r in subset):+.2f}" for k in fields) + " |")
    lines.extend(["", "Single-shot has the largest average gap under all four definitions. The midpoint gap "
                  "is positive for every model with single-shot, but E4B changes sign on the matched subset. "
                  "The five-model average for ZS+CoT also changes sign on this subset. The results are sensitive "
                  "to how source position is measured.", "",
                  "### Adjusted differences in mean fact F1 by model", ""])
    names = ["Text midpoint", "Images midpoint", "Gap", "Text start", "Images start", "Gap"]
    adjusted("all", names)
    lines.extend(["", "## Sensitivity to omitting individual documents", "",
                  "Minimum and maximum across ten refits using section midpoints. Each refit omits the same SDS from "
                  "both modes. The ranges describe sensitivity, not confidence intervals.", ""])
    header(["Text min", "Text max", "Images min", "Images max", "Gap min", "Gap max"])
    for r in summary:
        add(r, [f"{r[f'{mode}_midpoint_all_{bound}']:+.2f}"
                for mode in ("text", "images", "gap") for bound in ("min", "max")])
    lines.extend(["", "## Only targets in the same third in both inputs", "",
                  "Text uses character offsets and images use page coordinates. Each prompt retains 95 targets for "
                  "midpoints (76 first, 19 middle) and 94 for starts (80 first, 14 middle). "
                  "The two restrictions use different subsets. Models still include SDS and theme indicators.", ""])
    adjusted("same_third", names)
    lines.extend(["", "## Observed scores by section midpoint", "",
                  "Low is the count of responses with fact F1 below 50% divided by the number in that third. "
                  "F1 is the unadjusted mean fact F1 in percent. All five models have matched denominators.", ""])
    stats = {(r["model"], r["prompt"], r["mode"], r["third"]): r for r in raw
             if not r["doc"] and r["anchor"] == "midpoint" and r["selection"] == "all"}
    for mode in MODES:
        lines.extend(["### " + mode, ""])
        header(["First low/n", "First low %", "First F1", "Middle low/n", "Middle low %", "Middle F1"])
        for r in summary:
            fields = []
            for third in (1, 2):
                v = stats[r["model"], r["prompt"], mode, third]
                fields.extend([f"{v['low']}/{v['n']}", f"{v['low_pct']:.2f}", f"{v['mean_f1']:.2f}"])
            add(r, fields)
        lines.append("")
    lines.extend(["## Interpretation and replay", "",
                  "These are exploratory associations with section location. Only four themes span both midpoint thirds. "
                  "No section midpoint is in the last third. Positions were not manipulated and can differ from the actual "
                  "fact locations. Each target recurs across conditions. No hypothesis tests or causal claims are made.", "",
                  "Run `.venv/bin/python -B paper_experiments/r4_position_screen_20261216/by_input_prompt_all.py` from "
                  "the repository root. The script checks case scores against the main ledger, reproduces all 31B rows "
                  "and checks the pooled fits against the model analysis. The CSVs include recall and low-score shares.", "",
                  "- [Per-document and pooled scores](all_position_groups.csv)",
                  "- [Adjusted coefficients and all omissions](all_position_adjusted.csv)",
                  "- [Images minus text by model and prompt](all_position_images_minus_text.csv)",
                  "- [Summary with unrounded differences and ranges](all_position_comparison.csv)"])
    (OUT / "model_input_prompt.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
