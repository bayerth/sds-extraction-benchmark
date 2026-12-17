"""Wait for local Batch downloads, then run the offline Sol analysis and report."""
import argparse
import csv
from datetime import datetime
import fcntl
import json
from statistics import mean
import time

import analyze_sol as analysis

sol = analysis.sol
OUT = analysis.REPORT


def table(head, rows):
    def line(values):
        return "| " + " | ".join(map(str, values)) + " |"
    return "\n".join([line(head), line(["---"]*len(head)), *map(line, rows)])


def read(name):
    with (OUT / name).open() as stream:
        return list(csv.DictReader(stream))


def write_report():
    summary = read("summary.csv")
    contrasts = read("contrasts.csv")
    by_doc = read("by_doc.csv")
    sections = ["# Preliminary Sol CoT comparison", datetime.now().astimezone().isoformat(timespec="seconds"),
                "All 80 new OpenAI Batch responses cover ten SDSs, four themes and both input modes. "
                "The four themes are identifiers, GHS classification, physical and chemical properties, and safety-related properties. "
                "The eleven-theme comparison combines these with 580 archived Sol responses, including the seven remaining CoT themes. "
                "ZS denotes zero-shot, SS a single demonstration and CoT zero-shot with a reasoning instruction. "
                "Each condition used GPT-6.2 Sol with low reasoning effort, a 32,768-token completion limit, "
                "R2-r2 prompts and R2-r5 references with scorer v7. Inputs were PyMuPDF text or 150 dpi page images. "
                "One initial image request (Phillips identifiers) returned HTTP 503. Its unchanged Batch retry supplied the only retained response for that case. "
                "The original manuscript snapshot is unchanged."]
    for scope, title in [("new4", "Four newly completed themes"), ("all11", "All eleven themes")]:
        sections.append("## " + title)
        sections.append(table(["Mode", "Prompt", "Valid", "Defined", "Content F1 (%)", "Fact F1 (%)", "Pooled fact F1 (%)"],
            [[r["mode"], r["strategy"], r["valid"]+"/"+r["n"], r["defined"],
             *[f"{float(r[k]):.2f}" for k in ("content","fact","pooled")]] for r in summary if r["scope"] == scope]))
        sections.append("Paired fact F1 changes in percentage points. Wins, ties and losses refer to CoT.")
        sections.append(table(["Mode","Contrast","Pairs","Mean change","95% interval","W / T / L"],
            [[r["mode"],r["contrast"],r["n"],f"{float(r['delta']):+.2f}",
              f"[{float(r['low']):+.2f}, {float(r['high']):+.2f}]",
              " / ".join(r[k] for k in ("wins","ties","losses"))]
             for r in contrasts if r["scope"]==scope and r["metric"]=="fact"]))
        sections.append("Mean fact F1 by SDS (%). Each document contributes its defined themes.")
        values = {(r["doc"],r["mode"],r["strategy"]):float(r["fact"]) for r in by_doc if r["scope"]==scope}
        columns = [(mode,method) for mode in analysis.MODES for method in analysis.METHODS]
        sections.append(table(["SDS", *[f"{mode} {method}" for mode,method in columns]],
            [[doc,*[f"{values[doc,mode,method]:.2f}" for mode,method in columns]]
             for doc in sorted({k[0] for k in values})]))
    sections += ["## Interpretation and limitations"]
    for r in contrasts:
        if (r["scope"],r["contrast"],r["metric"]) == ("all11","CoT-ZS","fact"):
            relation = "includes zero" if float(r["low"])<=0<=float(r["high"]) else "excludes zero"
            sections.append(f"With {r['mode'].lower()}, CoT changed mean fact F1 by {float(r['delta']):+.2f} percentage points relative to ZS. The pointwise interval {relation}.")
    cases = read("cases.csv")
    scores = {(r["mode"], r["strategy"], r["doc"], r["theme"]): float(r["fact"])
              for r in cases if r["fact"]}
    keys = sorted({key[2:] for key in scores})
    docs = sorted({doc for doc, theme in keys})
    sections.append("### Sensitivity to individual documents")
    omitted = {}
    for mode in analysis.MODES:
        changes = {key: scores[mode,"CoT",*key] - scores[mode,"ZS",*key] for key in keys}
        omitted[mode] = {doc: mean(v for (d,t),v in changes.items() if d != doc) for doc in docs}
        doc, theme = max(keys, key=lambda key: abs(changes[key]))
        sections.append(f"For {mode.lower()}, the largest absolute change occurred on {doc}, {theme}. "
                        f"Fact F1 changed from {scores[mode,'ZS',doc,theme]:.2f}% to {scores[mode,'CoT',doc,theme]:.2f}%. "
                        f"Excluding this entire SDS leaves a mean CoT minus ZS difference of {omitted[mode][doc]:+.2f} points.")
    sections.append("Mean paired changes across the remaining nine SDSs (percentage points). "
                    "These post hoc checks retain the full sample for the primary estimates.")
    sections.append(table(["Omitted SDS","Text","Images"],
                          [[doc, *[f"{omitted[mode][doc]:+.2f}" for mode in analysis.MODES]] for doc in docs]))
    sections.append("Each defined case contributes equally to mean F1. Pooled F1 combines counts. "
                    "The paired bootstrap resamples ten whole SDSs with replacement 20,000 times (NumPy default generator, seed 20261213). "
                    "The intervals describe document sensitivity for this sample. The study has one response per condition, ten selected documents, "
                    "no independent annotation audit and no multiple-comparison adjustment. The new and historical responses were collected at different times.")
    sections.append("[Case ledger](cases.csv) · [Summary](summary.csv) · [Paired contrasts](contrasts.csv) · "
                    "[Per-theme scores](by_theme.csv) · [Per-document scores](by_doc.csv) · [Evidence hashes](sources.json)")
    text = "\n\n".join(sections) + "\n"
    target = OUT / "README.md"
    temp = target.with_suffix(".partial")
    temp.write_text(text)
    temp.replace(target)
    return text


def ready():
    parts = json.loads(sol.STATE.read_bytes())["shards"]
    if not analysis.retry.STATE.exists():
        return False
    parts += json.loads(analysis.retry.STATE.read_bytes())["shards"]
    if any(r["status"] in sol.provider.TERMINAL - {"completed"} for r in parts):
        raise RuntimeError("Inspect terminal Batch errors")
    return len(parts)==4 and all(r["status"]=="completed" and r.get("output_file") and
        (sol.OUT / "responses" / (r["output_file"]+".jsonl")).is_file() for r in parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    with (sol.OUT / ".report.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while args.wait and not ready():
            time.sleep(10)
        if not ready():
            raise SystemExit("Waiting for all downloads including the 503 recovery")
        analysis.main()
        print(write_report())
