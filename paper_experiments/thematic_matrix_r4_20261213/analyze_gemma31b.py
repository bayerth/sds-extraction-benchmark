"""Score the completed local Gemma R4 matrix offline and verify matched contrasts."""

from collections import Counter, defaultdict
from datetime import datetime
from itertools import combinations, product
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch

import numpy as np

import analyze_carbon as carbon
import analyze_sol as sol
from sol_report import table

m = sol.m
REPORT = m.HERE / "gemma31b-results"
MODES, METHODS = sol.MODES, sol.METHODS
sha = m.runtime.sha
read = carbon.read
key = carbon.key
select = carbon.select
SETTINGS = tuple(product(MODES, METHODS))


def load_local(files):
    frozen = json.loads(m.MANIFEST.read_bytes())["files"]
    assert sha(m.MANIFEST) == m.MANIFEST.with_suffix(".sha256").read_text().strip()
    for path, digest in frozen.items():
        assert sha(m.ROOT / path) == digest, path
    spec = {(r["model"], *key(r)): r for r in read(m.HERE / "requests.csv") if r["local"] == "True"}
    fresh = {}
    for arm in m.ORDER:
        cfg = m.load(arm)
        marker = m.OUT / arm / "complete.json"
        files[m.relative(marker)] = sha(marker)
        paths = {m.relative(path): case for case, path in m.previous.paths(cfg).items()}
        assert set(paths.values()) == m.previous.keys(cfg)
        digests = json.loads(marker.read_bytes())
        assert paths.keys() == digests.keys()
        fresh.update({(arm, *case): (path, digests[path]) for path, case in paths.items()})
    archived = {(r["model"], *key(r)): r for r in read(m.BASE / "cases.csv") if r["panel"] in ("A", "B")}
    earlier = json.loads((m.previous.HERE / "31b-text/results.json").read_bytes())
    rows = defaultdict(list)
    for r in read(m.HERE / "coverage.csv"):
        model, doc, theme = (r[field] for field in ("model", "doc", "theme"))
        if model not in m.LOCAL:
            continue
        ident = (model, *key(r))
        covered_source = r["source"]
        planned = spec.get(ident)
        if planned:
            path, digest = fresh.pop((planned["arm"], doc, theme))
        elif model == "31B":
            label = {"ZS": "zero_shot", "SS": "single_shot"}[r["strategy"]]
            evidence = earlier["evidence"][f"{doc}/{theme}"][label]
            path, digest = evidence["path"], evidence["sha256"]
        else:
            r = archived[ident]
            path, digest = r["source"], r["sha"]
        assert planned is not None or path == covered_source
        assert sha(m.ROOT / path) == digest, path
        files[path] = digest
        raw = json.loads((m.ROOT / path).read_bytes())
        assert raw["provider"] in ("lmstudio", "lm_studio") and raw["parse_status"] != "failed"
        assert raw["prompt_layout"] == "system-v1" and not raw["structured_output"]
        if planned:
            assert raw["prompt_sha1"] == planned["prompt_sha1"]
            assert raw["input_chars"] == int(planned["input_chars"])
        if model == "31B":
            info = raw["model_runtime"]
            assert info["instance_id"] == m.LOCAL[model] and info["model_format"] == "gguf"
            assert info["context_verified"] and info["context_length_loaded"] == 131072
        with patch.object(sol.batch, "MODEL", m.LOCAL[model]):
            row = sol.score(dict(r, source=path, sha=digest))
        if model == "31B" and not planned:
            fact = earlier["cases"][f"{doc}/{theme}"][label]["facts"]
            assert tuple(row[k] for k in ("tp", "fp", "fn")) == tuple(fact[f"fact_based_{k}"] for k in ("tp", "fp", "fn"))
        overlap = (raw["model_runtime"] or {}).get("overnight_request") or {}
        rows[model].append(dict(row, origin="new" if planned else "archived", seconds=raw["latency_s"],
                                section_start=overlap.get("section_31b_at_start"),
                                section_end=overlap.get("section_31b_at_end"), timestamp=raw["timestamp"]))
    assert not fresh
    assert Counter({name: sum(r["origin"] == "new" for r in block) for name, block in rows.items()}) == {"31B": 440, "E4B": 80}
    return rows


def load_hosted(model, files):
    path = m.HERE / f"{model.lower()}-results/cases.csv"
    files[m.relative(path)] = sha(path)
    rows = read(path)
    for r in rows:
        assert sha(m.ROOT / r["source"]) == r["sha"]
        for field in ("tp", "fp", "fn", "valid", "prompt_tokens", "completion_tokens", "reasoning_tokens"):
            r[field] = int(r[field])
        for field in ("fact", "content"):
            r[field] = float(r[field]) if r[field] else None
    return rows


def describe(rows):
    stats = carbon.describe(rows)
    stats["median_seconds"] = median(r["seconds"] for r in rows) if all(isinstance(r.get("seconds"), (int, float)) for r in rows) else None
    stats["section_starts"] = sum(r.get("section_start") is True for r in rows)
    stats["section_ends"] = sum(r.get("section_end") is True for r in rows)
    return stats


def evaluate(models):
    gemma = models["31B"]
    docs = sorted({r["doc"] for r in gemma})
    themes = sorted({r["theme"] for r in gemma})
    assert (len(docs), len(themes)) == (10, 11)
    expected = set(product(MODES, METHODS, docs, themes))
    gemma.sort(key=key)
    for block in models.values():
        block.sort(key=key)
        assert len(block) == 660 and set(map(key, block)) == expected
        for a, b in zip(gemma, block, strict=True):
            assert a["prompt"] == b["prompt"] and a["tp"]+a["fn"] == b["tp"]+b["fn"]
    for method, theme in product(METHODS, themes):
        assert len({r["prompt"] for r in select(gemma, strategy=method, theme=theme)}) == 1
    assert len({r["sha"] for r in gemma}) == 660

    weights = np.random.default_rng(20261213).multinomial(10, [.1]*10, size=20000)
    contrasts = []

    def compare(a, b, axis, group, contrast):
        for metric in ("fact", "content", "valid"):
            contrasts.append(carbon.paired(a, b, axis, group, contrast, docs, weights, metric))

    for mode in MODES:
        for before, after in combinations(METHODS, 2):
            compare(select(gemma, mode=mode, strategy=before), select(gemma, mode=mode, strategy=after),
                    "strategy", mode, f"{after}-{before}")
    for method in METHODS:
        compare(select(gemma, mode="Text", strategy=method), select(gemma, mode="Images", strategy=method),
                "mode", method, "Images-Text")
    for name in ("E4B", "Sol", "Carbon"):
        other = models[name]
        compare(other, gemma, None, "All", f"31B-{name}")
        for mode, method in SETTINGS:
            condition = dict(mode=mode, strategy=method)
            compare(select(other, **condition), select(gemma, **condition), None, f"{mode} {method}", f"31B-{name}")

    summary = []
    for model, rows in models.items():
        for mode, method in (("All", "All"), *SETTINGS):
            arm = rows if mode == "All" else select(rows, mode=mode, strategy=method)
            summary.append(dict(model=model, mode=mode, strategy=method, **describe(arm)))
    topics = []
    documents = []
    for field, labels, output in (("doc", docs, documents), ("theme", themes, topics)):
        for label, (mode, method) in product(labels, SETTINGS):
            group = select(gemma, mode=mode, strategy=method, **{field: label})
            output.append(dict(**{field: label}, mode=mode, strategy=method, **describe(group)))
    return {"cases": gemma, "summary": summary, "contrasts": contrasts, "by_doc": documents, "by_theme": topics}


def render(tables, ended):
    summary, contrasts = tables["summary"], tables["contrasts"]
    rows = select(summary, model="31B")[1:]
    overall = select(summary, mode="All")
    text = ["# Gemma 4 31B thematic R4 results", f"Completed {ended}.",
            "All 660 response cells cover ten Paper SDSs and eleven themes. The 440 new responses were joined with 220 archived text controls. "
            "Gemma 4 31B ran locally in GGUF Q4_K_M with 131,072 context tokens, Low reasoning, temperature 0 and a 32,768-token output limit. "
            "The inputs were full PyMuPDF text or all pages as 150 dpi images. Generation used thematic R2-r2 system-v1 prompts and scoring used R2-r5/v7. "
            "ZS is Zero-shot, SS a dynamic same-theme Single-shot and CoT Zero-shot with a reasoning instruction. Each cell has one retained response. "
            "All terminal responses parsed and no terminal API errors remained. Earlier API failures recovered on resume. "
            "Empty prediction/reference pairs contribute to validity and leave F1 undefined.",
            table(["Input", "Prompt", "Defined", "Mean content F1 (%)", "Mean fact F1 (%)", "Pooled fact F1 (%)", "Schema valid", "Median seconds"],
                  [[r["mode"], r["strategy"], r["defined"], f"{r['content']:.2f}", f"{r['fact']:.2f}", f"{r['pooled']:.2f}",
                    f"{r['valid']}/{r['n']}", f"{r['median_seconds']:.1f}"] for r in rows]),
            "## Paired contrasts",
            "Differences below are in percentage points. The percentile intervals use 20,000 paired, case-weighted bootstrap resamples of the ten whole documents, with seed 20261213."]
    text.append(table(["Group", "Fact F1 contrast", "Pairs", "Change", "95% interval", "Wins / ties / losses"],
                      [[r["group"], r["contrast"], r["n"], f"{r['delta']:+.2f}", f"[{r['low']:+.2f}, {r['high']:+.2f}]",
                        f"{r['wins']} / {r['ties']} / {r['losses']}"] for r in contrasts
                       if r["metric"] == "fact" and (not r["contrast"].startswith("31B-") or r["group"] == "All")]))
    text.append(table(["Model", "Defined / stored", "Mean fact F1 (%)", "Pooled fact F1 (%)", "Schema valid"],
                      [[r["model"], f"{r['defined']}/{r['n']}", f"{r['fact']:.2f}", f"{r['pooled']:.2f}", f"{r['valid']}/{r['n']}"]
                       for r in overall]))
    for name, field, title in (("by_doc", "doc", "SDS"), ("by_theme", "theme", "theme")):
        values = {(r[field], r["mode"], r["strategy"]): r["fact"] for r in tables[name]}
        text.extend((f"## Mean fact F1 by {title} (%)",
                     table([title, *[f"{mode} {prompt}" for mode, prompt in SETTINGS]],
                           [[item, *[f"{values[item, mode, prompt]:.2f}" for mode, prompt in SETTINGS]]
                            for item in sorted({i[0] for i in values})])))
    starts = sum(r["section_starts"] for r in rows)
    ends = sum(r["section_ends"] for r in rows)
    text += [f"The separate section runner was active at {starts} archived Text ZS request starts and {ends} ends. "
             "It was idle at both checks for the 440 new 31B calls. The latencies describe these sessions. "
             "The pointwise intervals reflect sensitivity to the sampled SDSs. They do not account for repeated generation, reference uncertainty or multiple comparisons.",
             "[Case ledger](cases.csv) · [Summary](summary.csv) · [Contrasts](contrasts.csv) · [By SDS](by_doc.csv) · [By theme](by_theme.csv) · [Evidence hashes](sources.json)"]
    return "\n\n".join(text) + "\n"


def main():
    files = {}
    models = load_local(files)
    models.update({model: load_hosted(model, files) for model in ("Sol", "Carbon")})
    tables = evaluate(models)
    REPORT.mkdir(exist_ok=True)
    for name, rows in tables.items():
        sol.save(f"{name}.csv", rows)
    ended = max(datetime.fromisoformat(r["timestamp"]) for r in tables["cases"]).astimezone()
    report = render(tables, ended.isoformat(timespec="seconds"))
    (REPORT / "README.md").write_text(report)
    for path in (Path(__file__), Path(sol.__file__), Path(carbon.__file__), m.MANIFEST,
                 m.HERE / "coverage.csv", m.HERE / "requests.csv", m.OUT / "events.jsonl",
                 m.OUT / "local.log", *REPORT.glob("*.csv"), REPORT / "README.md"):
        files[m.relative(path)] = sha(path)
    for r in select(tables["cases"], mode="Text", strategy="ZS"):
        for path in (Path("ground_truth_thematic_r2-r5") / r["doc"].removeprefix("SDS_") / (r["theme"] + ".json"),
                     Path("schemas_thematic_r2-r2") / (r["theme"] + ".json")):
            files[str(path)] = sha(path)
    sol.batch.write_json(REPORT / "sources.json", files)
    sol.archive(files)
    print(report)


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline only")), patch.object(sol, "REPORT", REPORT):
        main()
