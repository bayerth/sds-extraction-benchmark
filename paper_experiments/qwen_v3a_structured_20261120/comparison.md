# Qwen V3-a: prompt-only versus structured output, 2026-11-20

## Conditions and scope

Existing reports tmp/v3-a-none-eval and tmp/v3-a-none-structured-eval; eight
matched request keys per arm: Qwen qwen/qwen3.8-27b, Abamectin, sections 11/12/15/16,
pymupdf and multimodal, cot, repetition0, V3-a-d9908249, system-v1. This layout
is system-v1, unlike earlier document-prefix-v1 pilots. Same native evaluation
policy record-aligned-sentence-presence-v3. Reasoning none is user-specified run
context, not stored as effort metadata; all sixteen source results store zero
reasoning tokens. No new extraction or evaluator runs were performed.

Structured output is an API/schema + prompt-preparation condition, not a byte-
identical prompt with only a decoder switch: the structured route replaces the
inline schema with an instruction to use API response_format. Do not claim a
pure constrained-decoding causal effect. One document, one repetition and only
four selected difficult sections limit generalization. Run order/cache/server
conditions are not controlled, so timing differences are observational.

## Overall

| Metric | Prompt-only | Structured |
| --- | ---: | ---: |
| Pooled field accuracy | 75.37 | 52.69 |
| Equal-request/section macro accuracy | 75.32 | 60.19 |
| Mean runtime (s) | 300.58 | 249.55 |
| Total request time (s) | 2404.67 | 1996.41 |
| Fields evaluated | 2456 | 2729 |
| TP | 1119 | 872 |
| TN | 732 | 566 |
| FN | 268 | 687 |
| FP | 274 | 551 |
| WV | 57 | 40 |
| PC | 6 | 13 |
| Missing records | 37 | 83 |
| Extra records | 37 | 93 |
| Stored completion tokens | 32964 | 26687 |
| API failures | 0 | 0 |
| Schema failures | 0 | 0 |

Structured pooled accuracy changes -22.67 percentage points;
macro changes -15.13pp. Mean runtime is
16.98% shorter. Stored completion tokens
fall 19.04%. All eight pairs lose
accuracy and all eight are faster with structured output. Denominators differ
because unmatched/missing/extra records affect field counts. Higher FN/FP and
missing/extra rows explain score loss at the evaluator level; individual semantic
causes were not audited against PDFs here.

All eight structured raw JSON responses validate against their API schema and
finish with stop. Prompt-only saved outputs also have no schema failures, but
raw JSON/schema validity was not captured there; do not equate postprocessed
schema validity with raw structured validity. Record F1 54.07→45.56%; lexical
fact-unit F1 77.94→60.83%. Structural validity provides no content-quality gain.

## Per section (pooled modes; runtime is mean of two requests)

| Section | Prompt accuracy | Structured accuracy | Δ pp | Prompt s | Structured s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 11_TOXICOLOGICAL_INFORMATION | 90.25% | 59.01% | -31.24 | 476.96 | 422.85 |
| 12_ECOLOGICAL_INFORMATION | 36.45% | 17.17% | -19.28 | 286.60 | 233.43 |
| 15_REGULATORY_INFORMATION | 88.36% | 84.91% | -3.45 | 193.57 | 154.76 |
| 16_OTHER_INFORMATION | 82.16% | 79.66% | -2.51 | 245.21 | 187.17 |

## All paired requests

| Section / mode | Prompt % | Structured % | Prompt s | Structured s |
| --- | ---: | ---: | ---: | ---: |
| 11_TOXICOLOGICAL_INFORMATION / multimodal | 90.33 | 60.25 | 576.57 | 532.98 |
| 12_ECOLOGICAL_INFORMATION / multimodal | 17.31 | 17.03 | 377.39 | 348.45 |
| 15_REGULATORY_INFORMATION / multimodal | 87.93 | 84.48 | 273.03 | 262.29 |
| 16_OTHER_INFORMATION / multimodal | 80.35 | 78.29 | 327.49 | 299.51 |
| 11_TOXICOLOGICAL_INFORMATION / pymupdf | 90.17 | 57.78 | 377.35 | 312.71 |
| 12_ECOLOGICAL_INFORMATION / pymupdf | 63.67 | 17.31 | 195.81 | 118.40 |
| 15_REGULATORY_INFORMATION / pymupdf | 88.79 | 85.34 | 114.10 | 47.22 |
| 16_OTHER_INFORMATION / pymupdf | 84.02 | 81.03 | 162.94 | 74.84 |

## Per mode

| Mode | Prompt % | Structured % | Prompt s | Structured s | Time reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| multimodal | 68.07 | 53.08 | 388.62 | 360.81 | 7.16% |
| pymupdf | 83.36 | 52.30 | 212.55 | 138.29 | 34.94% |

## Evidence and interpretation

For this pilot prompt-only is preferable when content accuracy is primary.
Structured is faster but does not improve any selected section. Section11 loses
in both modes (~30–32pp); section12 is already weak in multimodal (~17% in both),
while pymupdf falls 63.67→17.31%. Section15/16 decline modestly (~2–3.5pp).
No model-independent recommendation or significance claim is justified.

comparison.json preserves overall, per-document (single Abamectin), section,
mode and all paired results plus source metadata; compare.py reproduces report
aggregation without rescoring. evidence.zip and manifest.json preserve source
reports, all sixteen original extraction results, V3-a templates and current
schemas/references with SHA-256. Snapshot references establish current bytes,
not historical annotation identity. No original outputs modified/deleted.
