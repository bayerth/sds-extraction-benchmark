"""Generate the final paired Qwen4 report from the offline replay."""
import csv
from decimal import Decimal
import json
from pathlib import Path
import re
from statistics import mean

import qwen4_retry_univar as retry
import qwen4_run as run

REPORT = run.HERE / "qwen4-results-660"


def read(name):
    with (REPORT / name).open() as stream:
        return list(csv.DictReader(stream))


def table(rows, groups):
    lines = ["| Group | Pairs | Defined | Local | OpenRouter | Local minus router (pp) | Valid local / router |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for row in rows:
        if row["group"] in groups:
            name = row["name"].removeprefix("SDS_").replace("_"," ")
            lines.append(f"| {name} | {row['n']} | {row['fact_pairs']} | {float(row['fact_local']):.2f} | "
                         f"{float(row['fact_router']):.2f} | {float(row['fact_delta']):+.2f} | "
                         f"{row['local_valid']} / {row['router_valid']} |")
    return "\n".join(lines)


def main():
    rows = read("summary.csv")
    cases = read("cases.csv")
    contrast = {r["group"]:r for r in read("contrasts.csv") if r["metric"]=="fact"}
    summary = rows[0]
    assert len(cases)==1320 and len({r["case"] for r in cases})==660
    left,right = read("replacement.csv")
    assert left["side"]=="local" and right["side"]=="router"
    source, = (body for cid,body in run.staged(run.inventory()) if cid == retry.CASE)
    block = source["messages"][1]["content"].split("Material number:")[-1].split("Key or legend")[0]
    message = json.loads(retry.TARGET.read_bytes())["response"]["choices"][0]["message"]["content"]
    numbers = json.loads(message.strip().removeprefix("```json").removesuffix("```"))["Identifiers"]["Numbers"]
    products = [item["Number"] for item in numbers if item["Type"]=="Product_Number"]
    assert len(products)==len(set(products))==17 and products==re.findall(r"\b\d{8}\b",block)
    assert (left["tp"],left["fp"],right["tp"],right["fp"])==("3","0","3","17")
    total = sum(Decimal(r["usd"]) for r in cases if r["side"]=="router")
    for a,b in zip(cases[::2],cases[1::2]):
        assert a["case"]==b["case"] and a["side"]=="local" and b["side"]=="router"
        assert a["finish"]==b["finish"]=="stop" and b["provider"]=="Darkbloom"
        assert a["reasoning_tokens"]==b["reasoning_tokens"]=="0"
        assert bool(a["fact"])==bool(b["fact"])
        if not a["fact"]:
            assert a["theme"]=="DE_TRGS_510_Storage_class"
            assert all(int(x[k])==0 for x in (a,b) for k in ("tp","fp","fn"))
    stats=[]
    for label,key in [("Mean field content F1 (%)","content"),("Pooled fact F1 (%)","pooled"),
                      ("Pooled precision (%)","precision"),("Pooled recall (%)","recall"),
                      ("Median time per request (s)","median_s")]:
        stats.append(f"| {label} | {float(summary['local_'+key]):.2f} | {float(summary['router_'+key]):.2f} |")
    for label,metric in [("Schema valid","valid"),("Repaired","repaired"),("Parse failures","failed")]:
        counts=[sum(r["side"]==side and (r["valid"]=="1" if metric=="valid" else r["parse"]==metric)
                    for r in cases) for side in ("local","router")]
        stats.append(f"| {label} | {counts[0]}/660 | {counts[1]}/660 |")
    def interval(group):
        c=contrast[group]
        return f"{float(c['low']):+.2f} to {float(c['high']):+.2f}"
    c=contrast["All"]
    body=f"""# Qwen4 local and OpenRouter comparison, 660 paired cases

## 15 December 2026 — Complete thematic R4 matrix

OpenRouter averaged **79.80% fact F1** and LM Studio **78.08%**. The paired difference (local minus hosted) was −1.72 percentage points, with an exploratory 95% document bootstrap interval of {interval('All')} pp. The interval includes zero. Dynamic Single-shot had the highest mean in both modes on both systems.

All 660 generations per system finished normally. All 659 pairs from the [interim report](../qwen4-results/README.md) reproduced exactly, including their scores and receipt hashes. One replacement was requested from Darkbloom INT4 at 06:54:28 CET on 15 December. It returned a complete schema-valid answer with zero reported reasoning tokens, costing USD {right['usd']}. The original interrupted HTTP 200 response had a nested 502 error and zero reported cost. It remains archived outside the scored set.

## Paired results

The R2-r5/v7 scorer leaves fact F1 undefined for 36 German storage-class pairs with empty predictions and references. All 660 pairs enter the schema-validity analysis. The 624 defined pairs include the completed but unparseable local Loctite personal-protection text ZS response, scored zero. The table shows mean fact F1 in percent. ZS means Zero-shot, SS dynamic Single-shot and CoT Zero-shot with an explicit reasoning instruction.

{table(rows,{'all','mode','arm'})}

Local scored higher in {c['wins']} defined pairs, lower in {c['losses']} and tied in {c['ties']}. Text and image differences had intervals of {interval('Text')} and {interval('Images')} pp, respectively. The text interval now also includes zero. The comparison used 20,000 paired resamples of the ten documents (seed 20261213). The analyses are exploratory, without multiplicity adjustment. The scorer was refined on study documents.

| Other metrics | Local | OpenRouter |
|---|---:|---:|
{chr(10).join(stats)}

The repaired flag can indicate extraction of a JSON object from surrounding prose. Latencies cover individual retained requests and exclude retry delays.

## Univar replacement

The [new pair](replacement.csv) covers Identifiers, text SS, Univar sulfuric acid. Both answers matched all three reference facts. Local fact F1 was 100.00%, hosted fact F1 was 26.09%. OpenRouter additionally classified 17 material numbers as Product_Number. All 17 match the source material-number block in order. The thematic reference omits them, so they count as surplus predictions. Whether they belong in this field warrants domain review. The reference and scoring rules remain unchanged.

## Conditions and cost

Both sides used the frozen R2-r2 system and user messages, 10 SDSs, 11 themes, full native PyMuPDF text or all pages as 150 dpi JPEGs, temperature 0, seed 42 and an output cap of 32,768. Each reported zero reasoning tokens. LM Studio ran Unsloth GGUF Q4_K_S via llama.cpp and used an empty closed thinking block as assistant prefill after an excluded pilot. All hosted responses used Darkbloom INT4 with reasoning effort none. No Chutes fallback occurred. Quantization, serving engines and the local prefill differ, limiting causal interpretation.

Reported usage cost was USD {total} (EUR {total/run.RATE:.4f} at the fixed 1.0754 rate). The additional USD 1.085 held for 31 HTTP 429 and four HTTP 502 rejections is a budget reserve for attempts without usage data. Even including those holds, the run is within EUR 3.

## By document

{table(rows,{'doc'})}

## By theme

{table(rows,{'theme'})}

[Case scores](cases.csv) · [Retained receipts](receipts.csv) · [Summary](summary.csv) · [Paired contrasts](contrasts.csv) · [Source hashes](sources.json) · [Archive checksum](evidence.sha256)

## Offline reproduction

From the repository root with the archived input and response directories present, run the following commands. The first step also verifies the previous 659 pairs against the interim CSV. The second checks the Univar material numbers in the frozen text.

```sh
.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/analyze_qwen4.py
.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/qwen4_report.py
```
"""
    (REPORT/"README.md").write_text(body)


if __name__=="__main__":
    main()
