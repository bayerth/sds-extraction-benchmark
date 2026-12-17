"""Score the 220 completed None/Low pairs with the thematic R2-r5/v7 policies."""

import json
from datetime import datetime
from itertools import product
from pathlib import Path
from statistics import mean
from unittest.mock import patch

import numpy as np

from paper_experiments.thematic_e4b_reasoning_20261215 import run as experiment
import analyze_carbon as carbon
import analyze_gemma31b as gemma
import analyze_sol as sol
from sol_report import table

REPORT = experiment.HERE / "results"
ARMS = ("low", "none")
MODES = tuple(experiment.MODES)
m = experiment.m


def collect(specs):
    rows = []
    for mode in MODES:
        fresh = experiment.saved(mode)
        expected = {(doc, theme) for md, doc, theme in specs if md == mode}
        if fresh.keys() != expected:
            raise ValueError(f"{mode} is incomplete: {len(fresh)} of {len(expected)} responses")
        for doc, theme in sorted(expected):
            spec = specs[mode, doc, theme]
            control = m.ROOT / spec["source"]
            paired = []
            for effort, path in zip(ARMS, (control, fresh[doc, theme]), strict=True):
                raw = json.loads(path.read_bytes())
                if m.runner.is_api_failure(raw):
                    raise ValueError(f"Retry the API-failed response for {mode} / {doc} / {theme}")
                sha = m.runtime.sha(path)
                if effort == "low":
                    assert sha == spec["sha"] and raw["reasoning_tokens"] > 0
                else:
                    experiment.verify_none(raw)
                    assert raw["prompt_layout"] == "system-v1" and not raw["structured_output"]
                    assert not raw["example_sources"] and raw["protocol"] == "openai"
                    if raw["data"] is not None:
                        assert raw["postprocessing_policy"] == "unicode-preserved-null-only-v2"
                with patch.object(sol.batch, "MODEL", experiment.MODEL):
                    entry = sol.score(spec if effort == "low" else dict(mode=mode, strategy="ZS", doc=doc,
                                               theme=theme, source=m.relative(path), sha=sha))
                paired.append((raw, entry))
            (low_raw, low), (none_raw, none) = paired
            for field in ("prompt_sha1", "input_chars", "text_conversion"):
                assert low_raw[field] == none_raw[field], (field, mode, doc, theme)
            assert low["tp"]+low["fn"] == none["tp"]+none["fn"]
            for effort, (raw, entry) in zip(ARMS, paired, strict=True):
                info = (raw["model_runtime"] or {}).get("overnight_request") or {}
                rows.append(dict(entry, effort=effort, seconds=raw["latency_s"],
                                 section_start=info.get("section_31b_at_start"),
                                 section_end=info.get("section_31b_at_end"), timestamp=raw["timestamp"],
                                 load_matches_low=raw["model_runtime"].get("load_config") == low_raw["model_runtime"].get("load_config")))
    assert len(rows) == 440
    return rows


def summarize(rows):
    left = {(r["mode"], r["doc"], r["theme"]): r for r in rows if r["effort"] == "low"}
    right = {(r["mode"], r["doc"], r["theme"]): r for r in rows if r["effort"] == "none"}
    assert left.keys() == right.keys()
    diffs = [right[k]["fact"]-left[k]["fact"] for k in sorted(left)
             if left[k]["fact"] is not None and right[k]["fact"] is not None]
    result = dict(pair_count=len(left), fact_pairs=len(diffs), fact_delta=mean(diffs) if diffs else None,
                  load_matches_low=sum(r["load_matches_low"] for r in right.values()))
    for effort, arm in zip(ARMS, (left, right), strict=True):
        result.update({f"{effort}_{k}": v for k, v in gemma.describe(list(arm.values())).items()})
    return result


def tables(rows):
    docs = sorted({r["doc"] for r in rows})
    themes = sorted({r["theme"] for r in rows})
    assert (len(docs), len(themes)) == (10, 11)
    weights = np.random.default_rng(20261213).multinomial(10, [.1]*10, size=20000)
    summary, contrasts, documents, topics = [], [], [], []
    for mode in ("All", *MODES):
        block = rows if mode == "All" else carbon.select(rows, mode=mode)
        low, none = (carbon.select(block, effort=effort) for effort in ARMS)
        summary.append(dict(mode=mode, **summarize(block)))
        for metric in ("fact", "content", "valid"):
            contrasts.append(carbon.paired(low, none, None, mode, "None-Low", docs, weights, metric))
        for field, names, output in (("doc", docs, documents), ("theme", themes, topics)):
            for name in names:
                subset = carbon.select(block, **{field: name})
                output.append(dict(mode=mode, **{field: name}, **summarize(subset)))
    return {"cases": rows, "summary": summary, "contrasts": contrasts, "by_doc": documents, "by_theme": topics}


def render(report):
    def values(row, field, as_text=str):
        return " → ".join(as_text(row[f"{effort}_{field}"]) for effort in ARMS)

    def decimal(value):
        return "undefined" if value is None else f"{value:.2f}"

    def signed(value):
        return "undefined" if value is None else f"{value:+.2f}"

    def score_table(rows, group):
        return table([group, "Pairs", "Defined fact pairs", "Mean fact F1 (%)", "Pooled fact F1 (%)",
                      "Mean paired fact Δ (pp)", "Schema valid"],
                     [[row[group], row["pair_count"], row["fact_pairs"], values(row, "fact", decimal),
                       values(row, "pooled", decimal), signed(row["fact_delta"]), values(row, "valid")]
                      for row in rows])

    summary = report["summary"]
    sections = ["# Gemma 4 E4B thematic Zero-shot reasoning comparison",
                "Ten Paper SDSs and eleven themes crossed with PyMuPDF and 150 dpi page images. "
                "All 220 new requests used reasoning `none` on Gemma 4 E4B GGUF Q4_K_M and were paired with the 220 archived R4 Zero-shot `low` responses. "
                "Each pair shares the R2-r2 system prompt and document input. R2-r5 references and thematic scorer v7 apply to both conditions. "
                "All requests used a 131,072-token context, temperature 0 and a 32,768-token completion limit. "
                "Results below show Low → None. Schema-valid counts include all retained answers. F1 is undefined when both predictions and references are empty.",
                score_table(summary, "mode"),
                f"The LM Studio load configuration matched the archived controls on {summary[0]['load_matches_low']}/220 pairs. "
                "All new responses recorded zero reasoning tokens. The native API may omit token details when none are reported. "
                "Latencies describe sessions that ran at different times and under potentially different load.",
                table(["Input", "Prompt tokens", "Completion tokens", "Reasoning tokens", "Median seconds", "Mean content F1 (%)", "Parse failures"],
                      [[r["mode"], values(r, "prompt_tokens"), values(r, "completion_tokens"), values(r, "reasoning_tokens"),
                        values(r, "median_seconds", decimal), values(r, "content", decimal), values(r, "parse_failures")]
                       for r in summary]),
                "## Paired contrasts",
                "Pointwise 95% intervals use 20,000 case-weighted bootstrap resamples of the ten SDSs (NumPy seed 20261213). "
                "Differences are None minus Low in percentage points. The run has one observation per condition.",
                table(["Input", "Metric", "Pairs", "Mean Δ", "95% interval", "Wins / ties / losses"],
                      [[r["group"], r["metric"], r["n"], signed(r["delta"]), f"[{signed(r['low'])}, {signed(r['high'])}]",
                        f"{r['wins']} / {r['ties']} / {r['losses']}"] for r in report["contrasts"]])]
    for mode, (name, field) in product(("All", *MODES), (("by_doc", "doc"), ("by_theme", "theme"))):
        sections.extend((f"### {mode} by {field}", score_table(carbon.select(report[name], mode=mode), field)))
    return "\n\n".join(sections) + "\n"


def complete():
    experiment.verify_manifest()
    rows = collect(experiment.controls())
    results = tables(rows)
    REPORT.mkdir(exist_ok=True)
    files = {r["source"]: r["sha"] for r in rows}
    with patch.object(sol, "REPORT", REPORT):
        for name, data in results.items():
            sol.save(name + ".csv", data)
        text = render(results)
        (REPORT / "README.md").write_text(text)
        for path in (experiment.MANIFEST, experiment.MANIFEST.with_suffix(".sha256"), experiment.CONTROLS,
                     Path(experiment.__file__), Path(__file__), REPORT / "README.md", *REPORT.glob("*.csv")):
            files[m.relative(path)] = m.runtime.sha(path)
        sol.batch.write_json(REPORT / "sources.json", files)
        sol.archive(files)
    last = max(datetime.fromisoformat(r["timestamp"]) for r in rows if r["effort"] == "none")
    heading = f"## {last.astimezone().date()} — Thematic E4B Zero-shot None/Low completed"
    overall = results["summary"][0]
    location = m.relative(REPORT)
    short = (f"Completed 220 paired E4B responses on R2-r5/v7. Mean paired fact F1 changed by "
             f"{overall['fact_delta']:+.2f} pp for None minus Low. The archive has request-level evidence, "
             "per-mode estimates and per-document and per-theme tables.")
    for name, body in (("PAPER_JOURNAL.md", text.split("\n\n", 1)[1]), ("PROJECT_JOURNAL.md", short)):
        path = m.ROOT / name
        if heading not in path.read_text():
            with path.open("a") as out:
                out.write(f"\n{heading}\n\n{body.rstrip()}\n\n[Report and evidence]({location}/README.md).\n")
    print(REPORT / "README.md")
