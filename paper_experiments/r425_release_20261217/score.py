"""Rescore the 5,060 current and 632 historical responses from the release."""
import csv
import hashlib
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from statistics import mean

from paper_experiments.thematic_r2_r1_20261211 import scorer_v2 as v2
from paper_experiments.thematic_r2_r5_scorer_v8_20261217 import scorer as v8
from src import sds_workflow as wf
from src.evaluation.legacy_field_evaluation import load_gt

PAPER = Path("paper/r4-25")
HERE = Path(__file__).parent
get_schema = lru_cache(None)(wf.load_schema)
get_gt = lru_cache(None)(load_gt)
MAIN = ("Carbon", "Sol", "E4B", "31B", "Qwen4 lokal")
usage = {}
times = {}
parse = Counter()
seen = set()


def read(path):
    with open(path, newline="") as stream:
        return list(csv.DictReader(stream))


def raw(row):
    path = Path(row["source"])
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == row["sha"] and row["sha"] not in seen, path
    seen.add(row["sha"])
    return json.loads(data)


def tokens(data):
    if "response" in data:
        info = data["response"]["usage"]
        reasoning = (info.get("completion_tokens_details") or {}).get("reasoning_tokens")
    else:
        info = data
        reasoning = info.get("reasoning_tokens")
    return info["prompt_tokens"], reasoning or 0, info["completion_tokens"]


def check_scores(row, prediction, scorer, revision, prefix):
    doc, theme = row["doc"], row["theme"]
    reference = get_gt("ground_truth_thematic_" + revision, doc, theme)
    schema = get_schema(theme, "schemas_thematic_r2-r1" if scorer is v2 else "schemas_thematic_r2-r2")
    facts = scorer.evaluate_fact_based(prediction, reference)
    units = Counter(scorer.evaluate_fields(prediction, reference, schema).counts)
    denom = 2 * units["TP"] + units["FP"] + units["FN"] + 2 * units["WV"] + units["PC"]
    content = 200 * units["TP"] / denom if denom else None
    for name in ("tp", "fp", "fn"):
        assert int(row[prefix + name]) == facts["fact_based_" + name], (row["source"], prefix, name)
    fact = facts["fact_based_f1"]
    for name, result in (("content", content), ("fact", None if fact is None else 100 * fact)):
        value = row[prefix + name]
        assert (value == "" if result is None else abs(float(value) - result) < 1e-7), (row["source"], prefix, name, value, result)
    if prefix:
        assert int(row[prefix + "exact"]) == units["section_exact_matches"], row["source"]


def current(row):
    data = raw(row)
    model, doc, theme = row["model"], row["doc"], row["theme"]
    schema = get_schema(theme, "schemas_thematic_r2-r2")
    if "data" in data:
        assert (data["doc_id"], data["section"]) == (doc, theme)
        text = data["raw_response"]
    else:
        assert data["custom_id"].endswith("." + doc + "." + theme)
        text = data["response"]["choices"][0]["message"]["content"]
    obj, status = wf.parse_json_response(text)
    if obj is not None:
        obj = wf.normalize_nulls(obj)
        if theme not in obj and len(obj) and theme in schema.get("properties", {}):
            obj = {theme: obj}
    if "data" in data:
        assert data["parse_status"] == status and data["data"] == obj, row["source"]
    assert int(row["valid"]) == int(obj is not None and not wf.validate(obj, schema)), row["source"]
    key = model, row["mode"], row["strategy"], doc, theme
    assert key not in usage
    usage[key] = tokens(data)
    if model in MAIN:
        parse[status] += 1
        times[key] = data.get("latency_s", data.get("seconds"))
    for version, scorer in (("v7_", v8.v7), ("v8_", v8)):
        check_scores(row, obj, scorer, "r2-r5", version)


def benchmark(rows):
    import sys
    sys.path.insert(0, str(PAPER.resolve()))
    from theme_labels import theme_label

    tex = (PAPER / "R4-25.tex").read_text()
    supplement = (PAPER / "Supplement-R4-25.tex").read_text()
    main = [r for r in rows if r["model"] in MAIN]
    counts = Counter()
    for r in main:
        if (r["model"], r["mode"], r["strategy"]) == ("Carbon", "images", "zs"):
            counts[r["theme"]] += int(r["v8_tp"]) + int(r["v8_fn"])
    assert len(counts) == 11 and sum(counts.values()) == 1527
    for theme, n in counts.items():
        assert any(theme_label(theme) + " & " in line and f" & {n} & " in line
                   for line in tex.splitlines()), theme
    tp, fp, fn = (sum(int(r["v8_" + k]) for r in main) for k in ("tp", "fp", "fn"))
    assert (tp, tp + fp, tp + fn) == (37289, 49069, 1527 * 30)
    assert sum(bool(r["v8_fact"]) for r in main) == 104 * 30
    invalid = [r for r in main if r["valid"] == "0"]
    assert len(invalid) == 371 and sum(r["model"] == "E4B" for r in invalid) == 355
    assert sum(float(r["v8_fact"] or -1) == 100 for r in invalid) == 30
    assert sum(r["valid"] == "1" and float(r["v8_fact"] or -1) == 0 for r in main) == 25
    changed = {r["sha"] for r in main if r["v7_fact"] != r["v8_fact"]}
    assert len(changed) == 16
    assert tp - sum(int(r["v7_tp"]) for r in main) == 139
    editions = read(HERE / "editions.csv")
    docs = {Path(r["source_file"]).stem: r["source_sha256"] for r in editions}
    assert set(docs) == {r["doc"] for r in main} and len(docs) == 10
    assert sum(int(r["pages"]) for r in editions) == 148
    assert Counter(r["language"] for r in editions) == Counter(EN=8, DE=2)
    migration = json.loads(Path("paper_experiments/thematic_r2_r2_20261211/content_conservation.json").read_text())
    evaluation = [r for r in migration if "SDS_" + r["document"] in docs]
    for group, n, entries in [(migration, 65, 591), (evaluation, 50, 374)]:
        assert len({r["reference"] for r in group}) == n
        assert sum(r["text_entries"] for r in group) == entries
    audit = Path("paper_experiments/v8_source_audit_20261217")
    reviewed = [r for r in read(audit / "cases.csv") if r["sha256"] in changed]
    assert {r["sha256"] for r in reviewed} == changed
    matches = Counter(r["case"] for r in read(audit / "matches.csv"))
    assert sum(int(r["added_tp"]) for r in reviewed) == 139
    for r in reviewed:
        assert docs[r["doc"]] == r["pdf_sha256"]
        assert matches[r["audit_id"]] == int(r["added_tp"])
    zeros = [r for r in main if float(r["v7_fact"] or -1) == 0]
    assert len(zeros) == 61 and sum(float(r["v8_fact"] or -1) > 0 for r in zeros) == 9
    for mode, name in (("text", "PyMuPDF text"), ("images", "Page images")):
        for prompt, label in (("zs", "ZS"), ("ss", "SS"), ("cot", "ZS+CoT")):
            group = [(k[0], p, p+c) for k, (p, _, c) in usage.items()
                     if k[0] in MAIN and k[1:3] == (mode, prompt)]
            assert len(group) == 550
            cells = [name, label]
            for i in (1, 2):
                peak = max(row[i] for row in group)
                winners = sorted({row[0].replace("Qwen4 lokal", "Qwen4 Low")
                                  for row in group if row[i] == peak})
                cells.append(f"{peak:,} ({' and '.join(winners)})")
            assert " & ".join(cells) in supplement, cells
    for model in MAIN:
        maxima = [max(col) for col in zip(*[(p, c, p+c) for k, (p, _, c) in usage.items()
                                             if k[0] == model])]
        if model in ("E4B", "31B", "Qwen4 lokal"):
            limit = 132096 if model == "Qwen4 lokal" else 131072
            maxima.extend([limit, limit - maxima[0] - 32768])
        assert " & ".join(f"{n:,}" for n in maxima) in supplement, model
    print("Table 2, reference and output counts, schema failures, sensitivity and token maxima verified")


def resources():
    assert parse == Counter(ok=1200, fenced=2096, repaired=4), parse
    table = []
    main = Counter()
    for model in MAIN:
        values = [v for k, v in usage.items() if k[0] == model]
        assert len(values) == 660
        p, r, c = map(sum, zip(*values))
        main.update(prompt=p, reasoning=r, completion=c)
        table.append((p, r, c-r, p+c))
    p, r, c = (main[k] for k in ("prompt", "reasoning", "completion"))
    assert (p, r, p+c) == (60314070, 2189243, 64128138)
    table.append((p, r, c-r, p+c))
    tex = (PAPER / "R4-25.tex").read_text()
    for vals in table:
        assert " & ".join(f"{n / 1e6:.3f}" for n in vals) in tex, vals
    lines = []
    for model in ("E4B", "Sol"):
        for prompt in ("zs", "ss"):
            cells = [model, prompt.upper()]
            for mode in ("text", "images"):
                keys = [k for k in times if k[:3] == (model, mode, prompt)]
                assert len(keys) == 110
                for i in (0, 2):
                    cells.append(f"{sum(usage[k][i] for k in keys):,}")
                if model == "E4B":
                    assert f"{mean(times[k] for k in keys):.2f}" in tex
            lines.append(" & ".join(cells) + r" \\")
    (PAPER / "data/r4-resources.tex").write_text("\n".join(lines) + "\n")
    earlier = read(HERE / "earlier-usage.csv")
    ids = {x["sha256"] for x in earlier}
    assert len(earlier) == len(ids) == 988 and not ids.intersection(seen)
    totals = [sum(v[i] for v in usage.values()) + sum(int(x[k]) for x in earlier)
              for i, k in enumerate(("input", "reasoning", "completion"))]
    assert totals == [109862580, 2781772, 5630479], totals
    print("Tables 6 and A1, E4B latency, parse counts, 64,128,138 main and 115,493,059 archive tokens verified")
    return {row["sha256"]: row for row in earlier}


models = MAIN + ("MLX None", "MLX Low", "Qwen4 None", "Qwen4 API")
rows = [r for r in read("paper_experiments/thematic_r2_r5_scorer_v8_20261217/cases.csv")
        if r["model"] in models]
assert len(rows) == 5060
for i, row in enumerate(rows):
    if i % 1000 == 0:
        print("Current responses verified:", i, flush=True)
    current(row)
benchmark(rows)
earlier = resources()
prior = [r for r in read("paper_experiments/thematic_manuscript_r4_20261213/cases.csv") if r["panel"] == "C"]
assert len(prior) == 632
for row in prior:
    data = raw(row)
    values = earlier[row["sha"]]
    assert tokens(data) == tuple(int(values[k]) for k in ("input", "reasoning", "completion"))
    check_scores(row, data["data"], v2, "r2-r1", "")
lines = []
for model in ("31B", "Carbon", "E4B", "Sol"):
    group = [r for r in prior if r["model"] == model]
    assert len(group) == 158
    tp, fp, fn, valid = (sum(int(r[k]) for r in group) for k in ("tp", "fp", "fn", "valid"))
    content, fact = (mean(float(r[k]) for r in group) for k in ("content", "fact"))
    pooled = 200 * tp / (2 * tp + fp + fn)
    lines.append(f"C & {model} & 158 & {content:.2f} & {fact:.2f} & {pooled:.2f} & {valid} & 158" + r" \\")
(PAPER / "data/r4-secondary.tex").write_text("\n".join(lines) + "\n")
print("Rescored 5,060 responses with v7 and v8, plus 632 earlier responses with R2-r1.")
