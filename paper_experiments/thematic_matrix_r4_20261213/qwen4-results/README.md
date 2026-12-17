# Qwen4 local and OpenRouter comparison

**Historical snapshot.** See the [complete 660-pair comparison](../qwen4-results-660/README.md) for updated scores.

## 2026-12-15 — Qwen4 matched thematic R4 results

Both workers exited. The local run recorded 660 complete generations by 06:06:10 CET on 15 December, with no retries in the main loop. OpenRouter returned 660 HTTP 200 receipts by 23:10:50 CET on 14 December. One contained a nested Darkbloom HTTP 502 disconnect, finish_reason error and truncated JSON. Exclude both sides of the Univar sulfuric acid text dynamic Single-shot Identifiers case. The primary comparison has 659 complete pairs. All 659 hosted completions used Darkbloom INT4. Chutes FP4 was never used. The receipts report USD 0.3882621456 (about EUR 0.36 at the fixed 1.0754 rate). The extra USD 1.085 held for 31 HTTP 429 and four HTTP 502 errors is a conservative budget reservation. Those errors lacked usage data. The separate nested failure reported zero cost.

### Design and denominator

Ten SDSs, eleven themes, full native PyMuPDF text or all pages as 150 dpi JPEGs, Zero-shot (ZS), dynamic Single-shot (SS) and Zero-shot with an explicit reasoning instruction (CoT). One retained answer per system and case. Common R2-r2 system and user messages were verified against the frozen input index. Temperature 0, seed 42, output limit 32,768. LM Studio ran Unsloth GGUF Q4_K_S via llama.cpp with context 132,096 and a closed empty thinking block as assistant prefill. The earlier pilot with 129 reasoning tokens is excluded. OpenRouter used reasoning effort none. Both arms reported zero reasoning tokens on the paired cases. Quantization, serving engines and the local prefill differ, so this comparison cannot isolate a single cause.

R2-r5/v7 mean per-case fact F1 in percent. All 659 complete pairs count toward validity. In 36 German storage-class cases both predictions and the reference contain no facts. Their F1 denominator is zero, leaving 623 defined pairs. One completed local Loctite personal-protection text ZS response could not be parsed and remains in the analysis with fact F1 zero. Excluding that pair gives 78.17% versus 80.01% across 622 defined pairs.

| Group | Completed | F1 pairs | Local | OpenRouter | Local minus router (pp) | Valid local / router |
|---|---:|---:|---:|---:|---:|---:|
| All | 659 | 623 | 78.04 | 79.88 | -1.84 | 620 / 640 |
| Text | 329 | 311 | 76.63 | 80.01 | -3.38 | 311 / 317 |
| Text ZS | 110 | 104 | 72.69 | 78.36 | -5.67 | 106 / 107 |
| Text SS | 109 | 103 | 80.83 | 84.11 | -3.27 | 104 / 106 |
| Text CoT | 110 | 104 | 76.41 | 77.61 | -1.20 | 101 / 104 |
| Images | 330 | 312 | 79.45 | 79.76 | -0.31 | 309 / 323 |
| Images ZS | 110 | 104 | 78.04 | 80.04 | -2.00 | 102 / 109 |
| Images SS | 110 | 104 | 82.03 | 80.28 | +1.75 | 106 / 107 |
| Images CoT | 110 | 104 | 78.28 | 78.95 | -0.67 | 101 / 107 |

### Interpretation

The local mean trailed by 1.84 percentage points. The exploratory paired 95% document bootstrap interval was −5.63 to +2.42 pp (20,000 draws over ten SDSs, seed 20261213). Local scored higher in 139 defined pairs, tied in 260 and lower in 224. Removing one document at a time gave differences from −3.16 to −0.98 pp. The text difference was −3.38 pp (−5.88 to −0.47), the image difference −0.31 pp (−6.02 to +6.44). These intervals are descriptive, without multiplicity adjustment. The sample is small and the scorer was refined on study documents.

Dynamic Single-shot led both systems in both input modes. Local image SS had the only positive local arm difference (+1.75 pp). Across themes local was strongest relative to hosted on Identifiers (+7.87 pp) and weakest on GHS labeling (−11.04 pp). On seven of ten documents OpenRouter had the higher mean. Direction reversed substantially on Roche ethanol and Roth acetone.

| Other paired metrics | Local | OpenRouter |
|---|---:|---:|
| Mean field content F1 (%) | 64.72 | 67.90 |
| Pooled fact F1 (%) | 74.39 | 77.69 |
| Pooled precision / recall (%) | 73.18 / 75.64 | 76.51 / 78.91 |
| TP / FP / FN | 6928 / 2539 / 2231 | 7227 / 2219 / 1932 |
| Schema valid after parsing | 620/659 (94.08%) | 640/659 (97.12%) |
| Parser status repaired | 59 | 2 |
| Parser status failed | 1 | 0 |
| Median request time, text (s) | 15.26 | 8.28 |
| Median request time, images (s) | 65.85 | 22.28 |
| Median request time, all (s) | 36.50 | 15.63 |

All repaired outputs were text cases. The repaired flag includes extracting a JSON object from surrounding prose. It does not imply that every such answer was syntactically malformed. Exact postprocessed objects agreed in 143/659 pairs. Raw response strings agreed in 120/659. Exact object equality is sensitive to array order and wording. Latencies exclude retries and downtime.

### By document

| Group | Completed | F1 pairs | Local | OpenRouter | Local minus router (pp) | Valid local / router |
|---|---:|---:|---:|---:|---:|---:|
| Acetone DE-EN Roth T906 | 66 | 66 | 81.29 | 73.23 | +8.06 | 56 / 64 |
| CarbonDioxide EN Linde | 66 | 66 | 82.67 | 85.35 | -2.67 | 62 / 66 |
| Chlorine EN Hach | 66 | 60 | 76.41 | 85.45 | -9.05 | 62 / 65 |
| EthanolBio EN Roche | 66 | 60 | 78.82 | 68.31 | +10.50 | 63 / 65 |
| Gasoline EN Phillips | 66 | 60 | 67.97 | 75.27 | -7.30 | 62 / 65 |
| Loctite406 DE Henkel | 66 | 66 | 74.10 | 77.13 | -3.04 | 62 / 61 |
| Piryt EN AkzoNobel | 66 | 60 | 79.33 | 82.23 | -2.90 | 62 / 63 |
| SULFURIC EN Univar | 65 | 59 | 90.11 | 87.18 | +2.93 | 65 / 65 |
| Sodium EN Ricca | 66 | 60 | 72.33 | 82.22 | -9.89 | 60 / 60 |
| ecovio PS1606 DE BASF | 66 | 66 | 77.28 | 82.69 | -5.41 | 66 / 66 |

### By theme

| Group | Completed | F1 pairs | Local | OpenRouter | Local minus router (pp) | Valid local / router |
|---|---:|---:|---:|---:|---:|---:|
| DE TRGS 510 Storage class | 60 | 24 | 100.00 | 98.61 | +1.39 | 60 / 60 |
| Identifiers | 59 | 59 | 91.84 | 83.97 | +7.87 | 59 / 59 |
| Physical Chemical Properties | 60 | 60 | 62.06 | 63.84 | -1.78 | 56 / 59 |
| Safety Related Properties | 60 | 60 | 59.91 | 65.65 | -5.74 | 55 / 58 |
| World Accidental Release Measures | 60 | 60 | 82.93 | 84.62 | -1.68 | 60 / 59 |
| World Firefighting Measures | 60 | 60 | 73.53 | 79.00 | -5.48 | 59 / 60 |
| World First Aid Measures | 60 | 60 | 91.90 | 91.20 | +0.71 | 60 / 60 |
| World GHS Classification | 60 | 60 | 77.94 | 81.36 | -3.41 | 58 / 60 |
| World GHS Labeling | 60 | 60 | 71.15 | 82.18 | -11.04 | 45 / 49 |
| World Handling and Storage | 60 | 60 | 77.03 | 74.96 | +2.08 | 57 / 59 |
| World Personal Protection Measures | 60 | 60 | 83.58 | 84.64 | -1.06 | 51 / 57 |

[Per-case results](cases.csv) · [All receipts](receipts.csv) · [Exclusion](excluded.csv) · [Summary](summary.csv) · [Contrasts](contrasts.csv) · [Source hashes](sources.json) · [Archive checksum](evidence.sha256)

### Archived reproduction

The verified evidence.zip preserves the 659-pair inputs, interrupted receipt, original analyzer, reference files and tables. Use an isolated copy with these archived files for historical replay. The live analyzer now targets the complete 660-pair set.
