"""Rebuild Tables 5 and 7 offline from archived responses and the matched case ledger."""
from theme_labels import theme_label

from pathlib import Path
import csv
import itertools
import statistics
import os
import sys
import hashlib
import json
from collections import Counter
from functools import lru_cache

stage = Path(__file__).resolve().parent
base = stage
root = Path(os.environ.get("SDS_PROJECT_ROOT", stage.parents[1])).resolve()
sys.path.insert(0, str(root))
src = stage / "evidence"
from src import sds_workflow as wf
from src.evaluation.legacy_field_evaluation import load_gt
from paper_experiments.thematic_r2_r5_scorer_v8_20261217 import scorer

get_schema = lru_cache(None)(wf.load_schema)
get_gt = lru_cache(None)(load_gt)
hosted_models = ["Carbon", "Sol"]
open_weight_models = ["31B", "Qwen4 lokal", "E4B"]
models = hosted_models + open_weight_models
modes = ["Text", "Images"]
prompts = ["ZS", "SS", "CoT"]


def label(s):
    return {"Qwen4 lokal": "Qwen4", "CoT": "ZS+CoT"}.get(s, s)


def read(file):
    with (src / file).open() as f:
        return list(csv.DictReader(f))


rows = [r for r in read("cases.csv") if r["model"] in models]
assert (
    len(rows)
    == len(
        set(
            tuple(r[x] for x in ("model", "mode", "strategy", "doc", "theme"))
            for r in rows
        )
    )
    == 3300
)

# Every cell must have a unique stored response. Replay the v8 projection and
# verify both existing F1 measures before appending exact-match indicators.
assert len({r["sha"] for r in rows}) == 3300
for r in rows:
    doc, theme = r["doc"], r["theme"]
    raw = (root / r["source"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == r["sha"]
    d = json.loads(raw)
    schema = get_schema(theme, str(root / "schemas_thematic_r2-r2"))
    gt = get_gt(str(root / "ground_truth_thematic_r2-r5"), doc, theme)
    assert gt is not None
    if r["model"] == "Qwen4 lokal":
        assert d["custom_id"].endswith("." + doc + "." + theme)
        obj, status = wf.parse_json_response(
            d["response"]["choices"][0]["message"]["content"]
        )
        if obj is not None:
            obj = wf.normalize_nulls(obj)
            if theme not in obj and len(obj) and theme in schema.get("properties", {}):
                obj = {theme: obj}
        assert int(obj is not None and not wf.validate(obj, schema)) == int(
            r["valid"]
        ), (r["source"], status)
    else:
        assert (doc, theme) == (d["doc_id"], d["section"])
        obj = d["data"]
    counts = Counter(scorer.evaluate_fields(obj, gt, schema).counts)
    facts = scorer.evaluate_fact_based(obj, gt)
    assert all(facts["fact_based_" + k] == int(r[k]) for k in ("tp", "fp", "fn")), r[
        "source"
    ]
    den = (
        2 * counts["TP"] + counts["FP"] + counts["FN"] + 2 * counts["WV"] + counts["PC"]
    )
    assert (
        not r["content"]
        if not den
        else abs(200 * counts["TP"] / den - float(r["content"])) < 1e-8
    ), r["source"]
    r["em"] = int(counts["section_exact_matches"])
    assert r["em"] in [0, 1] and (obj is not None or not r["em"])

summary = {
    (r["model"], r["mode"], r["strategy"]): r
    for r in read("summary.csv")
    if r["scope"] == "11" and r["model"] in models
}
theme_scores = {
    (r["model"], r["group"]): r for r in read("by_theme.csv") if r["model"] in models
}
themes = sorted({r["theme"] for r in rows})
names = [
    r.split(" & ")[0] for r in (base / "data/r4-themes.tex").read_text().splitlines()
]
assert len(themes) == len(names) == 11


def metric(model, mode="All", prompt="All", theme="All"):
    batch = [
        r
        for r in rows
        if r["model"] == model
        and (mode == "All" or r["mode"] == mode)
        and (prompt == "All" or r["strategy"] == prompt)
        and (theme == "All" or r["theme"] == theme)
    ]
    tp, fp, fn, valid = [
        sum(int(r[k]) for r in batch) for k in ("tp", "fp", "fn", "valid")
    ]

    def ratio(n, d):
        return n * 100 / d if d else None

    def mean(k):
        return statistics.mean(float(r[k]) for r in batch if r[k])

    res = dict(
        n=len(batch),
        defined=sum(bool(r["fact"]) for r in batch),
        valid=valid,
        exact=sum(r["em"] for r in batch),
        em=ratio(sum(r["em"] for r in batch), len(batch)),
        content=mean("content"),
        fact=mean("fact"),
        tp=tp,
        fp=fp,
        fn=fn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        pooled=ratio(2 * tp, 2 * tp + fp + fn),
    )
    if theme == "All" or mode == "All":
        check = (
            summary[model, mode, prompt]
            if theme == "All"
            else theme_scores[model, theme]
        )
        for k in [
            "n",
            "defined",
            "valid",
            "content",
            "fact",
            "tp",
            "fp",
            "fn",
            "pooled",
        ]:
            assert abs(res[k] - float(check[k])) < 1e-8, (model, k, res[k], check[k])
    return res


def export(name, records):
    with (stage / "evidence" / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys())
        w.writeheader()
        for row in records:
            w.writerow(
                {k: f"{v:.8f}" if type(v) == float else v for k, v in row.items()}
            )


def texrow(vals):
    return " & ".join(str(v) for v in vals) + r" \\"


def fmt(x, bold=False):
    val = f"{x:.2f}" if type(x) == float else str(x)
    return r"\textbf{" + val + "}" if bold else val


def column_leaders(values, fields):
    """Keep all ties per field and model group before rounding for display."""
    leaders = set()
    for group in (hosted_models, open_weight_models):
        for field in fields:
            best = max(values[m][field] for m in group)
            leaders.update((m, field) for m in group if values[m][field] == best)
    return leaders


out = []
records = []
detail = []
for mode, prompt in [("All", "All")] + list(itertools.product(modes, prompts)):
    if out:
        out.append(r"\midrule")
    values = {m: metric(m, mode, prompt) for m in models}
    leaders = column_leaders(
        values, ("em", "content", "fact", "precision", "recall", "pooled")
    )
    for j, (m, v) in enumerate(values.items()):
        assert v["n"] == (660 if mode == "All" else 110) and v["defined"] == (
            624 if mode == "All" else 104
        )
        records.append(dict(input=mode, prompt=label(prompt), model=label(m), **v))
        out.append(
            texrow(
                [mode if j == 0 else "", label(prompt) if j == 0 else "", label(m)]
                + [
                    fmt(v[k], (m, k) in leaders)
                    for k in (
                        "valid",
                        "em",
                        "content",
                        "fact",
                        "tp",
                        "fp",
                        "fn",
                        "precision",
                        "recall",
                        "pooled",
                    )
                ]
            )
        )
        if m == hosted_models[-1]:
            out.append(r"\modeldivider")
        if mode != "All":
            for theme, name in zip(themes, names):
                d = metric(m, mode, prompt, theme)
                assert d["n"] == 10 and d["defined"] == (
                    4 if theme == themes[0] else 10
                )
                detail.append(
                    dict(
                        input=mode,
                        prompt=label(prompt),
                        model=label(m),
                        theme=name,
                        theme_key=theme,
                        **d,
                    )
                )
            for k in ("n", "defined", "tp", "fp", "fn", "valid", "exact"):
                assert v[k] == sum(r[k] for r in detail[-11:])
assert len(records) == 35 and len(detail) == 330
export("panel-e-overview.csv", records)
export("panel-e-by-theme.csv", detail)
(stage / "data/panel-e-overview.tex").write_text("\n".join(out) + "\n")
themeout = []
for k, name in zip(themes, names):
    values = {m: metric(m, theme=k) for m in models}
    leaders = column_leaders(values, ("fact",))
    themeout.append(
        texrow(
            [theme_label(k)]
            + [
                fmt(v[field], (m, field) in leaders)
                for m, v in values.items()
                for field in ("content", "fact")
            ]
        )
    )
(stage / "data/panel-a-e-themes.tex").write_text("\n".join(themeout) + "\n")
export(
    "projected-em-cases.csv",
    [
        dict(
            model=label(r["model"]),
            input=r["mode"],
            prompt=label(r["strategy"]),
            doc=r["doc"],
            theme=r["theme"],
            defined_f1=int(bool(r["fact"])),
            exact=r["em"],
            sha256=r["sha"],
        )
        for r in rows
    ],
)
print(
    f"Verified {len(rows)} responses, {len(records)} overall and condition rows and {len(detail)} theme rows."
)
