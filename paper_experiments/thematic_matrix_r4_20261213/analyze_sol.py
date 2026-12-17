"""Reproduce the preliminary Sol comparison offline from completed Batch outputs."""
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import sol_batch as sol
import sol_retry as retry

m, stage, batch = sol.m, sol.stage, sol.batch
scorer = m.final.scorer
REPORT = m.HERE / "sol-results"
MODES = ("Text", "Images")
METHODS = ("ZS", "SS", "CoT")


def save(name, rows):
    with (REPORT / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def import_cases():
    state = json.loads(sol.STATE.read_bytes())
    specs = {stage.key(r): r for r in stage.rows() if r["model"] == "Sol"}
    assert len(specs) == 80 and state["index"] == sol.INDEX_SHA
    paths = {arm: m.previous.paths(m.load(arm)) for arm in {r["arm"] for r in specs.values()}}
    result, files = [], {}
    recovery = retry.prepare()
    extra, = recovery["shards"]
    assert extra["status"] == "completed" and extra["counts"]["completed"] == 1
    files[m.relative(retry.STATE)] = m.runtime.sha(retry.STATE)
    parts = list(zip(state["shards"], sol.inputs(), strict=True))
    parts.append((extra, {"ids": [retry.CID]}))
    for shard, expected in parts:
        assert all(shard[k] == v for k, v in expected.items())
        failed = int(shard["batch"] == recovery["original"])
        if failed:
            error_path = sol.OUT / "responses" / (shard["error_file"] + ".jsonl")
            files[m.relative(error_path)] = m.runtime.sha(error_path)
        if shard["status"] != "completed" or shard["counts"]["completed"] != len(shard["ids"]) - failed:
            raise ValueError(f'Check {shard["batch"]} before analysis')
        output = sol.OUT / "responses" / (shard["output_file"] + ".jsonl")
        files[m.relative(output)] = m.runtime.sha(output)
        for row in batch.read_jsonl(output):
            cid = row["custom_id"]
            assert cid in shard["ids"] and not row["error"] and row["response"]["status_code"] == 200
            r = specs.pop(cid)
            cfg = m.load(r["arm"])
            key = r["doc"], r["theme"]
            pdf = Path(cfg["sds_dir"]) / (r["doc"] + ".pdf")
            assert m.runtime.sha(pdf) == r["pdf_sha256"]
            case = dict(pdf=pdf, strategy="zero-shot-cot", theme=r["theme"],
                        prompt_sha1=r["prompt_sha1"], input_chars=int(r["input_chars"]), example_sources=[])
            path = paths[r["arm"]].get(key)
            if path is None:
                importer = stage.images if r["mode"] == "Images" else batch
                with patch.object(batch.dynamic, "build_prompt", m.prompt), patch.object(importer, "OUT", m.OUT / r["arm"]):
                    path = m.ROOT / importer.import_answer(cfg, case, row["response"], shard["batch"])
            raw = json.loads(path.read_bytes())
            assert raw["raw_api_response"] == row["response"]["body"]
            assert raw["model_runtime"]["batch_id"] == shard["batch"]
            assert raw["input_chars"] == case["input_chars"] and raw["prompt_sha1"] == r["prompt_sha1"]
            result.append(dict(r, source=m.relative(path), sha=m.runtime.sha(path), batch=shard["batch"]))
    assert not specs and len(result) == 80
    return result, files


def score(r):
    source = m.ROOT / r["source"]
    assert m.runtime.sha(source) == r["sha"]
    raw = json.loads(source.read_bytes())
    doc, theme = r["doc"], r["theme"]
    assert (raw["doc_id"], raw["section"], raw["mode"]) == (doc, theme, m.MODES[r["mode"]])
    assert raw["model"] == batch.MODEL and raw["strategy"] == m.STRATEGIES[r["strategy"]]
    assert not m.runner.is_api_failure(raw) and raw["repetition"] == 0
    gt = m.runner.load_gt("ground_truth_thematic_r2-r5", doc, theme)
    schema = m.workflow.load_schema(theme, "schemas_thematic_r2-r2")
    counts = Counter(scorer.evaluate_fields(raw["data"], gt, schema).counts)
    facts = scorer.evaluate_fact_based(raw["data"], gt)
    tp, fp, fn = (facts["fact_based_" + name] for name in ("tp", "fp", "fn"))
    denominator = 2*tp + fp + fn
    content_den = 2*counts["TP"] + counts["FP"] + counts["FN"] + 2*counts["WV"] + counts["PC"]
    valid = int(not raw["schema_errors"] and raw["parse_status"] != "failed")
    if "panel" in r:
        assert (tp, fp, fn, valid) == tuple(int(r[k]) for k in ("tp", "fp", "fn", "valid"))
        assert raw["prompt_sha1"] == r["prompt"]
    return dict(mode=r["mode"], strategy=r["strategy"], doc=doc, theme=theme, tp=tp, fp=fp, fn=fn,
                fact=200*tp/denominator if denominator else None,
                content=200*counts["TP"]/content_den if content_den else None,
                valid=valid, parse=raw["parse_status"], finish=raw.get("finish_reason"),
                prompt_tokens=raw["prompt_tokens"], completion_tokens=raw["completion_tokens"],
                reasoning_tokens=raw.get("reasoning_tokens") or 0, prompt=raw["prompt_sha1"],
                source=r["source"], sha=r["sha"], batch=r.get("batch", ""))


def archived():
    with (m.BASE / "cases.csv").open() as stream:
        return [r for r in csv.DictReader(stream) if r["model"] == "Sol" and
                (r["panel"] == "A" or (r["panel"], r["strategy"]) == ("B", "CoT"))]


def describe(group):
    def total(key):
        return sum(r[key] for r in group)
    def mean(key):
        values = [r[key] for r in group if r[key] is not None]
        return np.mean(values) if values else None
    tp, fp, fn = map(total, ("tp", "fp", "fn"))
    return dict(n=len(group), defined=sum(r["fact"] is not None for r in group),
                valid=total("valid"), parse_failures=sum(r["parse"] == "failed" for r in group),
                limited=sum(r["finish"] == "length" for r in group),
                content=mean("content"), fact=mean("fact"), tp=tp, fp=fp, fn=fn,
                pooled=200*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
                prompt_tokens=total("prompt_tokens"), completion_tokens=total("completion_tokens"),
                reasoning_tokens=total("reasoning_tokens"))


def contrast(group, base, metric, docs, weights):
    def select(method):
        return {(r["doc"], r["theme"]): r[metric] for r in group
                if r["strategy"] == method and r[metric] is not None}
    a, b = select(base), select("CoT")
    keys = sorted(a.keys() & b.keys())
    diffs = np.array([b[k]-a[k] for k in keys]) * (100 if metric == "valid" else 1)
    ids = [docs.index(k[0]) for k in keys]
    counts = np.bincount(ids, minlength=10)
    sums = np.bincount(ids, diffs, minlength=10)
    assert min(counts) > 0
    lo, hi = np.quantile((weights @ sums) / (weights @ counts), [.025, .975])
    return dict(contrast="CoT-"+base, metric=metric, n=len(keys), delta=diffs.mean(),
                low=lo, high=hi, wins=(diffs>1e-10).sum(), ties=(abs(diffs)<=1e-10).sum(),
                losses=(diffs < -1e-10).sum())


def archive(files):
    """Keep local evidence independent of the temporary raw output directories."""
    target = REPORT / "evidence.zip"
    temp = target.with_suffix(".partial")
    with ZipFile(temp, "w", ZIP_DEFLATED) as out:
        for name, digest in sorted(files.items()):
            data = (m.ROOT / name).read_bytes()
            assert hashlib.sha256(data).hexdigest() == digest
            out.writestr(name, data)
        out.writestr("sources.json", (REPORT / "sources.json").read_bytes())
    with ZipFile(temp) as check:
        assert check.testzip() is None
        assert all(hashlib.sha256(check.read(k)).hexdigest() == v for k, v in files.items())
    temp.replace(target)
    (REPORT / "evidence.sha256").write_text(m.runtime.sha(target) + "  evidence.zip\n")


def main():
    REPORT.mkdir(exist_ok=True)
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline only")):
        new, files = import_cases()
        rows = [score(r) for r in archived()+new]
    rows.sort(key=lambda r: (r["mode"], r["doc"], r["theme"], r["strategy"]))
    docs = sorted({r["doc"] for r in rows})
    themes = sorted({r["theme"] for r in rows})
    four = {r["theme"] for r in new}
    assert (len(docs), len(themes), len(four)) == (10, 11, 4)
    assert len(rows) == len({(r["mode"],r["strategy"],r["doc"],r["theme"]) for r in rows}) == 660
    for theme in themes:
        block = [r for r in rows if r["theme"] == theme]
        for doc in docs:
            assert len({r["tp"] + r["fn"] for r in block if r["doc"] == doc}) == 1
        for method in METHODS:
            assert len({r["prompt"] for r in block if r["strategy"] == method}) == 1
    weights = np.random.default_rng(20261213).multinomial(10, [.1]*10, size=20000)
    summaries, contrasts, documents, topics = [], [], [], []
    for scope, selected in (("new4",four), ("all11",themes)):
        for mode in MODES:
            group = [r for r in rows if r["mode"] == mode and r["theme"] in selected]
            for method in METHODS:
                arm = [r for r in group if r["strategy"] == method]
                label = dict(scope=scope, mode=mode, strategy=method)
                summaries.append(dict(**label, **describe(arm)))
                for doc in docs:
                    documents.append(dict(**label, doc=doc, **describe([r for r in arm if r["doc"] == doc])))
                if scope == "all11":
                    for theme in themes:
                        topics.append(dict(**label, theme=theme, **describe([r for r in arm if r["theme"] == theme])))
            for base in ("ZS", "SS"):
                for metric in ("fact", "content", "valid"):
                    contrasts.append(dict(scope=scope, mode=mode, **contrast(group, base, metric, docs, weights)))
    for name, data in [("cases", rows), ("summary", summaries), ("contrasts", contrasts),
                       ("by_doc", documents), ("by_theme", topics)]:
        save(name+".csv", data)
    files.update({r["source"]: r["sha"] for r in rows})
    for path in (sol.STATE, stage.INDEX, m.MANIFEST, m.HERE / "requests.csv",
                 m.BASE / "cases.csv", Path(__file__), Path(sol.__file__), Path(retry.__file__),
                 m.HERE / "sol_report.py",
                 *sol.OUT.glob("batch_*.json"), *REPORT.glob("*.csv")):
        files[m.relative(path)] = m.runtime.sha(path)
    batch.write_json(REPORT / "sources.json", files)
    archive(files)
    print((REPORT / "summary.csv").read_text())
    print((REPORT / "contrasts.csv").read_text())


if __name__ == "__main__":
    main()
