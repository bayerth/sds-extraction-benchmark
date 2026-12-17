# Qwen4 local and OpenRouter comparison, 660 paired cases

## 15 December 2026 — Complete thematic R4 matrix

OpenRouter averaged **79.80% fact F1** and LM Studio **78.08%**. The paired difference (local minus hosted) was −1.72 percentage points, with an exploratory 95% document bootstrap interval of -5.58 to +2.58 pp. The interval includes zero. Dynamic Single-shot had the highest mean in both modes on both systems.

All 660 generations per system finished normally. All 659 pairs from the [interim report](../qwen4-results/README.md) reproduced exactly, including their scores and receipt hashes. One replacement was requested from Darkbloom INT4 at 06:54:28 CET on 15 December. It returned a complete schema-valid answer with zero reported reasoning tokens, costing USD 0.000296784. The original interrupted HTTP 200 response had a nested 502 error and zero reported cost. It remains archived outside the scored set.

## Paired results

The R2-r5/v7 scorer leaves fact F1 undefined for 36 German storage-class pairs with empty predictions and references. All 660 pairs enter the schema-validity analysis. The 624 defined pairs include the completed but unparseable local Loctite personal-protection text ZS response, scored zero. The table shows mean fact F1 in percent. ZS means Zero-shot, SS dynamic Single-shot and CoT Zero-shot with an explicit reasoning instruction.

| Group | Pairs | Defined | Local | OpenRouter | Local minus router (pp) | Valid local / router |
|---|---:|---:|---:|---:|---:|---:|
| All | 660 | 624 | 78.08 | 79.80 | -1.72 | 621 / 641 |
| Text | 330 | 312 | 76.71 | 79.84 | -3.13 | 312 / 318 |
| Text ZS | 110 | 104 | 72.69 | 78.36 | -5.67 | 106 / 107 |
| Text SS | 110 | 104 | 81.02 | 83.55 | -2.53 | 105 / 107 |
| Text CoT | 110 | 104 | 76.41 | 77.61 | -1.20 | 101 / 104 |
| Images | 330 | 312 | 79.45 | 79.76 | -0.31 | 309 / 323 |
| Images ZS | 110 | 104 | 78.04 | 80.04 | -2.00 | 102 / 109 |
| Images SS | 110 | 104 | 82.03 | 80.28 | +1.75 | 106 / 107 |
| Images CoT | 110 | 104 | 78.28 | 78.95 | -0.67 | 101 / 107 |

Local scored higher in 140 defined pairs, lower in 224 and tied in 260. Text and image differences had intervals of -5.86 to +0.02 and -6.02 to +6.44 pp, respectively. The text interval now also includes zero. The comparison used 20,000 paired resamples of the ten documents (seed 20261213). The analyses are exploratory, without multiplicity adjustment. The scorer was refined on study documents.

| Other metrics | Local | OpenRouter |
|---|---:|---:|
| Mean field content F1 (%) | 64.78 | 67.83 |
| Pooled fact F1 (%) | 74.40 | 77.63 |
| Pooled precision (%) | 73.19 | 76.38 |
| Pooled recall (%) | 75.65 | 78.91 |
| Median time per request (s) | 36.27 | 15.57 |
| Schema valid | 621/660 | 641/660 |
| Repaired | 59/660 | 2/660 |
| Parse failures | 1/660 | 0/660 |

The repaired flag can indicate extraction of a JSON object from surrounding prose. Latencies cover individual retained requests and exclude retry delays.

## Univar replacement

The [new pair](replacement.csv) covers Identifiers, text SS, Univar sulfuric acid. Both answers matched all three reference facts. Local fact F1 was 100.00%, hosted fact F1 was 26.09%. OpenRouter additionally classified 17 material numbers as Product_Number. All 17 match the source material-number block in order. The thematic reference omits them, so they count as surplus predictions. Whether they belong in this field warrants domain review. The reference and scoring rules remain unchanged.

## Conditions and cost

Both sides used the frozen R2-r2 system and user messages, 10 SDSs, 11 themes, full native PyMuPDF text or all pages as 150 dpi JPEGs, temperature 0, seed 42 and an output cap of 32,768. Each reported zero reasoning tokens. LM Studio ran Unsloth GGUF Q4_K_S via llama.cpp and used an empty closed thinking block as assistant prefill after an excluded pilot. All hosted responses used Darkbloom INT4 with reasoning effort none. No Chutes fallback occurred. Quantization, serving engines and the local prefill differ, limiting causal interpretation.

Reported usage cost was USD 0.3885589296 (EUR 0.3613 at the fixed 1.0754 rate). The additional USD 1.085 held for 31 HTTP 429 and four HTTP 502 rejections is a budget reserve for attempts without usage data. Even including those holds, the run is within EUR 3.

## By document

| Group | Pairs | Defined | Local | OpenRouter | Local minus router (pp) | Valid local / router |
|---|---:|---:|---:|---:|---:|---:|
| Acetone DE-EN Roth T906 | 66 | 66 | 81.29 | 73.23 | +8.06 | 56 / 64 |
| CarbonDioxide EN Linde | 66 | 66 | 82.67 | 85.35 | -2.67 | 62 / 66 |
| Chlorine EN Hach | 66 | 60 | 76.41 | 85.45 | -9.05 | 62 / 65 |
| EthanolBio EN Roche | 66 | 60 | 78.82 | 68.31 | +10.50 | 63 / 65 |
| Gasoline EN Phillips | 66 | 60 | 67.97 | 75.27 | -7.30 | 62 / 65 |
| Loctite406 DE Henkel | 66 | 66 | 74.10 | 77.13 | -3.04 | 62 / 61 |
| Piryt EN AkzoNobel | 66 | 60 | 79.33 | 82.23 | -2.90 | 62 / 63 |
| SULFURIC EN Univar | 66 | 60 | 90.28 | 86.16 | +4.11 | 66 / 66 |
| Sodium EN Ricca | 66 | 60 | 72.33 | 82.22 | -9.89 | 60 / 60 |
| ecovio PS1606 DE BASF | 66 | 66 | 77.28 | 82.69 | -5.41 | 66 / 66 |

## By theme

| Group | Pairs | Defined | Local | OpenRouter | Local minus router (pp) | Valid local / router |
|---|---:|---:|---:|---:|---:|---:|
| DE TRGS 510 Storage class | 60 | 24 | 100.00 | 98.61 | +1.39 | 60 / 60 |
| Identifiers | 60 | 60 | 91.97 | 83.01 | +8.97 | 60 / 60 |
| Physical Chemical Properties | 60 | 60 | 62.06 | 63.84 | -1.78 | 56 / 59 |
| Safety Related Properties | 60 | 60 | 59.91 | 65.65 | -5.74 | 55 / 58 |
| World Accidental Release Measures | 60 | 60 | 82.93 | 84.62 | -1.68 | 60 / 59 |
| World Firefighting Measures | 60 | 60 | 73.53 | 79.00 | -5.48 | 59 / 60 |
| World First Aid Measures | 60 | 60 | 91.90 | 91.20 | +0.71 | 60 / 60 |
| World GHS Classification | 60 | 60 | 77.94 | 81.36 | -3.41 | 58 / 60 |
| World GHS Labeling | 60 | 60 | 71.15 | 82.18 | -11.04 | 45 / 49 |
| World Handling and Storage | 60 | 60 | 77.03 | 74.96 | +2.08 | 57 / 59 |
| World Personal Protection Measures | 60 | 60 | 83.58 | 84.64 | -1.06 | 51 / 57 |

[Case scores](cases.csv) · [Retained receipts](receipts.csv) · [Summary](summary.csv) · [Paired contrasts](contrasts.csv) · [Source hashes](sources.json) · [Archive checksum](evidence.sha256)

## Offline reproduction

From the repository root with the archived input and response directories present, run the following commands. The first step also verifies the previous 659 pairs against the interim CSV. The second checks the Univar material numbers in the frozen text.

```sh
.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/analyze_qwen4.py
.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/qwen4_report.py
```
