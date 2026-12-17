"""Verify the S12 source audit and Tables S31-S34. Optional offline v8 replay."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LABELS = ["representation", "additional", "scope", "unsupported"]
SHEETS = ["Roth", "Linde", "Hach", "Roche", "Phillips", "Henkel", "Piryt", "Univar", "Ricca", "BASF"]
THEMES = ["Physical_Chemical_Properties", "Safety_Related_Properties"]
MODELS = ["Carbon", "Sol", "31B", "Qwen4 lokal", "E4B"]


def read(name):
    with (HERE / "evidence" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(root, cases, audit):
    sys.path.insert(0, str(root))
    from paper_experiments.thematic_r2_r5_scorer_v8_20261217 import scorer
    from src import sds_workflow as wf

    expected = Counter()
    for (model, doc, theme), case in cases.items():
        raw = root / case["source"]
        require(digest(raw) == case["sha"], str(raw))
        ref = root / "ground_truth_thematic_r2-r5" / doc[4:] / (theme + ".json")
        sheet = root / "data/sds_paper" / (doc + ".pdf")
        hashes = digest(ref), digest(sheet)
        data = json.loads(raw.read_bytes())
        if model == "Qwen4 lokal":
            require(data["custom_id"].endswith("." + doc + "." + theme), doc)
            obj, _ = wf.parse_json_response(data["response"]["choices"][0]["message"]["content"])
            if obj is not None:
                obj = wf.normalize_nulls(obj)
                if theme not in obj and obj:
                    obj = {theme: obj}
        else:
            require((doc, theme) == (data["doc_id"], data["section"]), doc)
            obj = data["data"]
        result = scorer.evaluate_fact_based(obj, json.loads(ref.read_bytes()))
        for key in ("tp", "fp", "fn"):
            require(result["fact_based_" + key] == int(case[key]), (model, doc, theme, key))
        for item in result["details"]:
            if item["outcome"] == "FP":
                expected[model, doc, theme, item["prediction_path"], item["prediction"], hashes[0], hashes[1]] += 1
    actual = Counter((r["model"], r["doc"], r["theme"], r["prediction_path"], r["scored_unit"],
                      r["reference_sha256"], r["sds_sha256"]) for r in audit)
    require(expected == actual, "Scored units or input digests differ from the ledger")


def tables(cases, audit):
    """Return S31 (Carbon), S32 (model totals), S33 and S34 (one per theme)."""
    docs = sorted({doc for _, doc, _ in cases})
    require(len(docs) == 10, "Unexpected number of SDSs")
    source = {}
    for name in SHEETS:
        source[name], = [doc for doc in docs if name in doc]

    def count(model, theme=None, name=None):
        items = Counter(r["category"] for r in audit if r["model"] == model
                        and (theme is None or r["theme"] == theme)
                        and (name is None or r["doc"] == source[name]))
        return [items[label] for label in LABELS]

    def total(rows):
        return [sum(col) for col in zip(*rows.values())]

    carbon = {}
    for name in SHEETS:
        cells = []
        for theme in THEMES:
            values = count("Carbon", theme, name)
            cells.extend(values[:3] + [sum(values)])
        carbon[name] = cells + [cells[3] + cells[7]]
    carbon["Total"] = total(carbon)
    summary = {}
    for model in MODELS:
        subset = [r for (m, _, _), r in cases.items() if m == model]
        tp, fp, fn = [sum(int(r[key]) for r in subset) for key in ("tp", "fp", "fn")]
        require(tp + fn == 398, model)
        summary[model.split()[0]] = [tp + fp, tp, fn, fp] + count(model)
    summary["Total"] = total(summary)
    detail = []
    for theme in THEMES:
        rows = {name: [v for m in MODELS for v in count(m, theme, name)[:3]] for name in SHEETS}
        rows["Total"] = total(rows)
        detail.append(rows)
    require(summary["Total"][-1] == 0, "Add an unsupported column to S31, S33 and S34")
    return [carbon, summary, *detail]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="Full checkout for offline scorer replay")
    args = parser.parse_args()
    cases = {(r["model"], r["doc"], r["theme"]): r for r in read("cases.csv")
             if r["model"] in MODELS and r["mode"] == "Images" and r["strategy"] == "ZS" and r["theme"] in THEMES}
    audit = read("property-fp-audit.csv")
    require(len(cases) == 100 and [int(r["id"]) for r in audit] == list(range(1, 970)), "Incomplete audit")
    counts = Counter()
    for r in audit:
        k = r["model"], r["doc"], r["theme"]
        require(r["response_sha256"] == cases[k]["sha"] and r["category"] in LABELS, r["id"])
        require(r["pdf_pages"] and r["rationale"], r["id"])
        counts[k] += 1
    for k, case in cases.items():
        require(counts[k] == int(case["fp"]), k)
    if args.project:
        replay(args.project.resolve(), cases, audit)

    tex = (HERE / "Supplement-R4-25.tex").read_text(encoding="utf-8").split(r"\label{sec:property-audit}")[1]
    parts = tex.split(r"\begin{tabular}")[1:]
    require(len(parts) >= 4, "Missing S12 tables")
    for number, (table, part) in enumerate(zip(tables(cases, audit), parts), 31):
        lines = part.split(r"\end{tabular}")[0].splitlines()
        for name, cells in table.items():
            line, = [line for line in lines if line.startswith(name + " &")]
            require(cells == [int(x) for x in line.rstrip("\\").split("&")[1:]], (number, name))
    for index, (name, values) in enumerate(tables(cases, audit)[1].items()):
        if name != "Total":
            token = "/".join(map(str, [4 - index, name, *values[4:7]]))
            require(token in tex, ("Figure S2", token))
    print("S31-S34 verified for 100 responses and 969 FP.", dict(Counter(r["category"] for r in audit)))


if __name__ == "__main__":
    main()

