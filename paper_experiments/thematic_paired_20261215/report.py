"""Build the English methods and evidence tables from analyze.py outputs."""
from itertools import combinations
from pathlib import Path
import json

here = Path(__file__).resolve().parent
data=json.loads((here/"tables.json").read_text())
models=data["models"]
summaries=data["summary"][:42]
pairs=[r for r in data["contrasts"] if r["scope"]=="11" and r["metric"]=="fact"]
arms=["Text ZS","Text SS","Text CoT","Images ZS","Images SS","Images CoT"]
text=[]


def table(head,rows):
    def line(v):
        return "| "+" | ".join(map(str,v))+" |"
    text.append("\n".join([line(head),line(["---"]+["---:"]*(len(head)-1)),*map(line,rows)]))


def effect(kind,fixed,a,b):
    v,=[r for r in pairs if (r["kind"],r["fixed"],r["left"],r["right"])==(kind,fixed,a,b)]
    s=f"{v['delta']:+.2f} [{v['low']:+.2f}, {v['high']:+.2f}]"
    return f"**{s}**" if v["low"]>0 or v["high"]<0 else s


def name(m):
    return m.replace("lokal","local")


text.extend(["# Paired thematic SDS results, 15 December 2026",
"""Gemini 4 Carbon led on five of six mean fact F1 comparisons. GPT-6.2 Sol led on text single-shot. All ten text single-shot intervals for pairs among the five highest overall systems included zero. This does not establish equivalence. The highest single mean was 90.85% with Carbon and zero-shot page images.

The table labels refer to tested systems. Qwen4 35B A3B ran via OpenRouter on Darkbloom INT4 or locally with Q4_K_S and assistant prefill. Both disabled internal reasoning. The two GGUF Gemma 4 models, Carbon and Sol requested Low. CoT is the additional prompt instruction. Serving, reasoning, sampling and quantization differ across systems.

The main comparison includes 3,960 responses, one per system, SDS, theme, input and prompt. Matched R2-r2 system prompt hashes and R2-r5/v7 reference fact counts agree across all six systems. All 110 responses contribute to schema validity per condition. For F1, six empty German storage-class cases leave 104 matched pairs. Mean F1 weights each defined case equally. Pooled F1 uses summed counts. The separate MLX comparison adds 440 responses.""",
"## Mean fact F1 (%)"])
table(["System",*arms,"All","Content F1","Pooled fact F1","Valid / 660"],
      [[name(m),*[f"{summaries[7*i+j]['fact']:.2f}" for j in [1,2,3,4,5,6,0]],
        f"{summaries[7*i]['content']:.2f}",f"{summaries[7*i]['pooled']:.2f}",summaries[7*i]["valid"]] for i,m in enumerate(models)])
text.extend(["## Paired differences in percentage points",
"""Each entry is the first condition minus the second with the pointwise 95% document bootstrap interval. Bold intervals exclude zero. NumPy default_rng(20261213) drew 20,000 samples of ten SDSs with replacement using multinomial counts. Every selected SDS contributes all its pairs with multiplicity. Intervals describe sensitivity to the observed mix of ten selected documents. They omit generation variation, annotation uncertainty and multiplicity adjustment. Interpret all contrasts as exploratory. Each individual condition includes 104 F1 pairs. An aggregate across three or six conditions has 312 or 624 pairs, still in ten clusters."""])
for group in [("All prompts",["All All","Text All","Images All"]),("Text",arms[:3]),("Page images",arms[3:])]:
    text.append("### "+group[0])
    table(["System A minus B",*[s.replace("All All","All six").replace(" All","") for s in group[1]]],
          [[name(a)+" − "+name(b),*[effect("Model",k,a,b) for k in group[1]]] for a,b in combinations(models,2)])
for mode in ("Text","Images"):
    text.append("### Prompt effects on "+mode.lower())
    table(["System","SS − ZS","CoT − ZS","CoT − SS"],[[name(m),*[effect("Prompt",m+" / "+mode,a,b)
        for a,b in (("SS","ZS"),("CoT","ZS"),("CoT","SS"))]] for m in models])
text.append("### Page images minus text")
table(["System","ZS","SS","CoT","All prompts"],[[name(m),*[effect("Input",m+" / "+s,"Images","Text")
        for s in ("ZS","SS","CoT","All")]] for m in models])
text.append("### Prompt change on text minus the same change on images")
table(["System","SS − ZS","CoT − ZS","CoT − SS"],[[name(m),*[effect("Interaction",m+" / "+s,"Text","Images")
        for s in ("SS-ZS","CoT-ZS","CoT-SS")]] for m in models])
text.append("## Previously discussed contrasts and sensitivity checks")
table(["Finding","Observed result"],[
    ["Sol minus E4B", "Panel A (ZS and SS) "+effect("Panel A","ZS + SS","Sol","E4B")+". All six conditions "+effect("Model","All All","Sol","E4B")+"."],
    ["E4B schema validity, SS minus ZS", "Text +30.00 pp [15.45, 42.73]. Images +35.45 pp [25.45, 45.45]. Both fact F1 intervals include zero."],
    ["Sol on the four newly completed themes", "CoT minus ZS was +4.52 pp [1.00, 9.17] for text and −0.21 pp [−1.52, 1.07] for images."],
    ["Sol text CoT minus ZS", "Roth GHS improved from 7.14% to 90.91%. Excluding Roth leaves +1.02 pp overall."],
    ["Sol image CoT minus ZS", "Roche personal protection fell from 100% to 0%. Excluding Roche changes the mean difference to +0.40 pp."],
    ["31B image SS minus ZS", "GHS classification +20.02 pp and handling and storage −41.80 pp, with −0.90 pp across themes."],
    ["Qwen4 API minus local", "All six condition-specific fact F1 intervals include zero. The schema rate difference is +3.03 pp [0.91, 5.61] across 660 pairs."],
    ["Separate MLX E4B Low minus None", "Text "+effect("MLX","Text ZS","MLX Low","MLX None")+". Images "+effect("MLX","Images ZS","MLX Low","MLX None")+". Removing the Linde GHS image case with a varying v7 reference count leaves +10.36 pp."]])
for key,title in [("by_doc","SDS"),("by_theme","Theme")]:
    text.append("## Mean fact F1 by "+title+" (%)")
    group=data[key]
    table([title,"Defined",*map(name,models)],[[g,group[i]["defined"],*[f"{r['fact']:.2f}" for r in group if r["group"]==g]]
          for i,g in enumerate(dict.fromkeys(r["group"] for r in group))])
text.extend(["## Evidence and reproduction",
"""Run `analyze.py` followed by `report.py` in this directory with Python and NumPy. Both are offline. Each row in [cases](cases.csv) contains a response or receipt path and SHA-256. [Source ledgers](sources.json) identify the archived inputs. E4B combines the matched manuscript records with the two completed 40-row CoT reports. The analysis uses the [31B](../thematic_matrix_r4_20261213/gemma31b-results/README.md), [Carbon](../thematic_matrix_r4_20261213/carbon-results/README.md), [Sol](../thematic_matrix_r4_20261213/sol-results/README.md), [final Qwen4](../thematic_matrix_r4_20261213/qwen4-results-660/README.md) and [separate MLX](../thematic_e4b_mlx_reasoning_20261215/results/README.md) records. One Qwen4 local parse failure remains in the study. Superseded API attempts do not contribute additional observations. No v8 rescoring.

[Workbook](../../outputs/sds_paired_20261215/SDS-Vergleiche.xlsx) · [Conditions](summary.csv) · [All paired contrasts](contrasts.csv) · [Per-document differences and leave-one-out means](document_effects.csv) · [Per-theme differences](theme_effects.csv) · [Largest absolute changes](largest_changes.csv).

In the ledgers, scope 4 covers identifiers, GHS classification, physical and chemical properties and safety-related properties. Scope 7 covers the complementary themes. Scope 11 includes both. These are overlapping summaries. The joint input and prompt contrasts change both factors and do not isolate either. In interaction rows, a and b are the two changes in percentage points. The signs in all tables use unrounded scores.""".replace("\\`","`")])
(here/"README.md").write_text("\n\n".join(text)+"\n")
