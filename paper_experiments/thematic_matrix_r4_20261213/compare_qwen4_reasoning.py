"""Compare the completed local Qwen4 Low and None runs with the frozen v7 scorer."""

from collections import Counter, defaultdict
from datetime import datetime
import json
from pathlib import Path
from statistics import mean, median
from unittest.mock import patch

import numpy as np

import analyze_qwen4 as replay
import qwen4_low as low
from sol_report import table

m, sol, carbon = replay.m, replay.sol, replay.carbon
REPORT = m.HERE / "qwen4-reasoning-paired-20261216"
BASELINE = replay.REPORT / "cases.csv"
EXACT = m.ROOT / "paper/r4-25/evidence/projected-em-cases.csv"
ARMS = ("none", "low")


def collect(index):
    baseline = {r["case"]: r for r in carbon.read(BASELINE) if r["side"] == "local"}
    exact = {r["sha256"]: int(r["exact"]) for r in carbon.read(EXACT) if r["model"] == "Qwen4"}
    assert set(baseline) == set(index["items"]) and len(exact) == len(baseline) == 660
    assert low.completed(index) == replay.local.completed(index) == set(baseline)
    assert {k:v for k,v in replay.local.SETTINGS.items() if k != "reasoning_effort"} == low.SETTINGS
    rows = []
    differences = []
    for cid, source in low.inputs.staged(index):
        prior = baseline[cid]
        doc, theme = prior["doc"], prior["theme"]
        prompt = m.dynamic.prompt_hash(source["messages"][0]["content"])
        assert prior["prompt"] == prompt
        schema = m.workflow.load_schema(theme, "schemas_thematic_r2-r2")
        gt = m.runner.load_gt("ground_truth_thematic_r2-r5", doc, theme)
        pair = []
        runtimes = []
        for effort, root in zip(ARMS, (replay.local.RAW, low.RAW), strict=True):
            path = root / (cid + ".json")
            receipt = json.loads(path.read_bytes())
            assert receipt["refs"] == index["items"][cid]
            runtime = receipt["runtime"]
            assert runtime["quantization"]["name"] == "Q4_K_S"
            runtimes.append(runtime["instance"])
            reply = receipt["response"]
            choice, = reply["choices"]
            assert choice["finish_reason"] == "stop" and not choice.get("error") and not reply.get("error")
            usage = reply["usage"]
            meta = dict(case=cid, mode=prior["mode"], strategy=prior["strategy"], doc=doc, theme=theme,
                        prompt=prompt, side="local", effort=effort, seconds=receipt["seconds"], finish=choice["finish_reason"],
                        prompt_tokens=usage["prompt_tokens"], completion_tokens=usage["completion_tokens"],
                        reasoning_tokens=usage["completion_tokens_details"]["reasoning_tokens"],
                        source=m.relative(path), sha=replay.sha(path))
            scores, parsed = replay.score(choice["message"]["content"], doc, theme, source, meta, reply["model"])
            em = int(sol.scorer.evaluate_fields(parsed, gt, schema).counts["section_exact_matches"])
            assert em in (0, 1) and (parsed is not None or em == 0)
            if effort == "low":
                assert scores["parse"] != "failed"
            if effort == "none":
                assert meta["source"] == prior["source"] and meta["sha"] == prior["sha"]
                assert em == exact[meta["sha"]]
                assert all(str(scores[k]) == prior[k] for k in ("tp", "fp", "fn", "valid", "parse"))
                for metric in ("fact", "content"):
                    assert (scores[metric] is None and not prior[metric]) or abs(scores[metric]-float(prior[metric])) < 1e-8
            pair.append(dict(meta, **scores, exact=em, em=100*em, reference_facts=scores["tp"]+scores["fn"]))
        assert runtimes[0] == runtimes[1]
        if pair[0]["reference_facts"] != pair[1]["reference_facts"]:
            differences.append(dict(case=cid, none_facts=pair[0]["reference_facts"], low_facts=pair[1]["reference_facts"]))
        rows.extend(pair)
    assert len(rows) == 1320 and len({r["sha"] for r in rows}) == 1320
    assert set(Counter((r["effort"],r["mode"],r["strategy"]) for r in rows).values()) == {110}
    return rows, differences


def summarize(rows):
    docs = sorted({r["doc"] for r in rows})
    weights = np.random.default_rng(20261213).multinomial(10, [.1]*10, size=20000)
    groups = defaultdict(list)
    for row in rows:
        for scope, name in (("all", "All"), ("mode", row["mode"]), ("prompt", f"{row['mode']} {row['strategy']}"),
                            ("document", f"{row['mode']} {row['doc']}"), ("theme", f"{row['mode']} {row['theme']}")):
            groups[scope, name].append(row)
    summary, contrasts = [], []
    for (scope, name), block in sorted(groups.items()):
        left, right = (carbon.select(block, effort=effort) for effort in ARMS)
        assert [r["case"] for r in left] == [r["case"] for r in right]
        defined = [(a,b) for a,b in zip(left,right,strict=True) if a["fact"] is not None and b["fact"] is not None]
        same = dict(group=scope, name=name, pairs=len(left), fact_pairs=len(defined))
        for i, (effort, arm) in enumerate(zip(ARMS, (left,right), strict=True)):
            counts = carbon.describe(arm)
            same.update({f"{effort}_{key}": val for key,val in counts.items() if key != "fact"})
            same[f"{effort}_fact"] = mean(pair[i]["fact"] for pair in defined) if defined else None
            same[f"{effort}_exact"] = sum(r["exact"] for r in arm)
            same[f"{effort}_em"] = mean(r["em"] for r in arm)
            same[f"{effort}_median_seconds"] = median(r["seconds"] for r in arm)
        summary.append(same)
        if scope in ("all", "mode", "prompt"):
            for metric in ("fact", "em"):
                contrasts.append(carbon.paired(left,right,None,name,"Low-None",docs,weights,metric))
            if scope in ("all", "mode"):
                populated = [{r["case"] for r in arm if r["reference_facts"]} for arm in (left,right)]
                assert populated[0] == populated[1]
                contrasts.append(carbon.paired(*[[r for r in arm if r["case"] in populated[0]] for arm in (left,right)],
                                               None,name,"Low-None",docs,weights,"em") | {"metric":"em_populated"})
    return summary, contrasts


def render(summary, contrasts, differences):
    sections = ["# Local Qwen4 Low versus None with scorer v7",
                "Both local Qwen4 35B A3B runs used GGUF Q4_K_S, llama.cpp, 132,096 context tokens, temperature 0, seed 42 and a 32,768-token output limit. "
                "The 660 pairs share the same R2-r2 system and user content, the ten SDSs, eleven themes and three prompting strategies. "
                "The None deployment used the empty closed thinking prefill. The Low deployment used a verified load-time template without that prefill. "
                "We scored both deployments with R2-r5 references and v7. Both arms include all 660 responses. "
                "One archived None text answer failed JSON parsing and keeps its native zero fact F1 and zero projected EM.",
                "Mean fact F1 uses pairs with both scores defined. Pooled fact F1 combines fact counts. Projected EM gives each complete case one binary score. "
                "The paired difference is Low minus None, with pointwise 95% document bootstrap intervals from 20,000 draws (seed 20261213)."]
    headline = {r["name"]: r for r in summary if r["group"] in ("all", "mode")}
    effects = {(r["group"],r["metric"]):r for r in contrasts}

    def effect(name, metric):
        r = effects[name,metric]
        return f"{r['delta']:+.2f} [{r['low']:+.2f}, {r['high']:+.2f}]"

    def score(value):
        return f"{value:.2f}" if value is not None else "undefined"

    sections.append(table(["Input", "Defined F1 pairs", "Fact F1 None → Low (%)", "Fact delta (pp)", "EM None → Low", "EM delta (pp)"],
        [[name, r["fact_pairs"], f"{r['none_fact']:.2f} → {r['low_fact']:.2f}", effect(name,"fact"),
          f"{r['none_exact']}/{r['pairs']} → {r['low_exact']}/{r['pairs']}", effect(name,"em")]
         for name,r in ((name,headline[name]) for name in ("Text","Images","All"))]))
    sections.append(table(["Input", "Pooled fact F1 None → Low (%)", "Valid None → Low", "Median seconds None → Low", "Populated-case EM delta (pp)"],
        [[name, f"{r['none_pooled']:.2f} → {r['low_pooled']:.2f}", f"{r['none_valid']} → {r['low_valid']}",
          f"{r['none_median_seconds']:.2f} → {r['low_median_seconds']:.2f}", effect(name,"em_populated")]
         for name,r in ((name,headline[name]) for name in ("Text","Images","All"))]))
    sections.append("## Results by input mode and prompt")
    sections.append(table(["Condition", "Fact F1 None → Low (%)", "Paired fact delta (pp)", "EM None → Low", "Paired EM delta (pp)"],
        [[r["name"], f"{r['none_fact']:.2f} → {r['low_fact']:.2f}", effect(r["name"],"fact"),
          f"{r['none_exact']}/{r['pairs']} → {r['low_exact']}/{r['pairs']}", effect(r["name"],"em")]
         for r in summary if r["group"] == "prompt"]))
    sections.append("## Results by SDS")
    sections.append(table(["Input and SDS", "Fact pairs", "Fact F1 None → Low (%)", "EM None → Low"],
        [[r["name"], r["fact_pairs"], f"{score(r['none_fact'])} → {score(r['low_fact'])}",
          f"{r['none_exact']}/{r['pairs']} → {r['low_exact']}/{r['pairs']}"]
         for r in summary if r["group"] == "document"]))
    sections.append(f"The v7 reference-fact counts differed between arms in {len(differences)} pairs. "
                    "The output ledger retains native v7 counts and the reference-count audit. "
                    "The intervals measure sensitivity to the sampled SDSs with one generation per condition. "
                    "Latency describes the observed serving sessions.")
    sections.append("[Case ledger](cases.csv) · [Summaries](summary.csv) · [Contrasts](contrasts.csv) · [Evidence hashes](sources.json)")
    return "\n\n".join(sections) + "\n"


def main():
    m.runtime.verify()
    index = low.inputs.inventory()
    for doc, digest in index["pdf_sha256"].items():
        assert replay.sha(Path(m.load("carbon-text-ss")["sds_dir"])/(doc+".pdf")) == digest
    rows, differences = collect(index)
    summary, contrasts = summarize(rows)
    REPORT.mkdir(exist_ok=True)
    sol.save("cases.csv", rows)
    sol.save("summary.csv", summary)
    sol.save("contrasts.csv", contrasts)
    sol.batch.write_json(REPORT/"reference_count_differences.json", differences)
    (REPORT/"README.md").write_text(render(summary,contrasts,differences))
    files = {r["source"]:r["sha"] for r in rows}
    for path in (Path(__file__), Path(replay.__file__), Path(low.__file__), Path(sol.scorer.__file__), BASELINE,
                 EXACT, low.inputs.STAGE/"index.json", low.OUT/"template.json", low.OUT/"preflight.json",
                 *Path("ground_truth_thematic_r2-r5").glob("*/*.json"), *REPORT.glob("*.csv"),
                 REPORT/"README.md", REPORT/"reference_count_differences.json"):
        files[m.relative(path)] = replay.sha(path)
    sol.batch.write_json(REPORT/"sources.json", files)
    sol.archive(files)
    print(REPORT/"README.md")


if __name__ == "__main__":
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline only")), \
            patch.object(sol, "REPORT", REPORT), patch.object(m.workflow, "build_prompt", m.prompt):
        main()
