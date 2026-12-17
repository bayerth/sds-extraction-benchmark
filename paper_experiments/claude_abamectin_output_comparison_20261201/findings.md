# Claude Opus 5.5 vs GPT-6.1 Sol: output-format pilots

2026-12-01. Existing saved evaluations, no inference/rescoring. Each model has
8 matched successful pairs: Abamectin development SDS,11/12/15/16,ZS/FS,1rep,
V5a/system-v1,PyMuPDF,low,temp0,seed42,16384output,1800s,Unicode-preserved-v1,
no explicit service tier/provider restrictions. Strict-v4 and anchored-facts-v3.
Claude within-pair inputs/converter/example provenance match; configs differ only
in output mode and paths. Both arms8/8rawJSON/schema valid independently checked.

| Model / metric | Prompt-only | Structured |
| --- | ---: | ---: |
| Claude: Pooled field accuracy | 83.31 | 87.67 |
| Claude: Macro field accuracy | 80.84 | 83.14 |
| Claude: Pooled normalized field EM | 71.65 | 79.15 |
| Claude: Anchored fact micro F1 | 77.67 | 75.68 |
| Claude: Anchored fact macro F1 | 83.65 | 78.82 |
| Claude: Mean seconds | 32.43 | 49.90 |
| Sol: Pooled field accuracy | 87.65 | 89.24 |
| Sol: Macro field accuracy | 87.62 | 88.87 |
| Sol: Pooled normalized field EM | 76.28 | 80.97 |
| Sol: Anchored fact micro F1 | 78.02 | 83.92 |
| Sol: Anchored fact macro F1 | 82.06 | 87.83 |
| Sol: Mean seconds | 47.50 | 43.41 |

## Claude per-pair results

| Strategy | Section | Field accuracy prompt / structured % | Anchored fact F1 prompt / structured % |
| --- | --- | ---: | ---: |
| few-shot | 11 | 84.77 / 93.27 | 52.17 / 57.27 |
| few-shot | 12 | 89.88 / 94.63 | 94.04 / 96.64 |
| few-shot | 15 | 74.14 / 74.14 | 94.74 / 94.74 |
| few-shot | 16 | 81.53 / 83.23 | 94.44 / 90.07 |
| zero-shot | 11 | 87.27 / 94.80 | 61.54 / 65.16 |
| zero-shot | 12 | 74.13 / 65.00 | 85.14 / 56.92 |
| zero-shot | 15 | 74.14 / 68.10 | 94.74 / 74.42 |
| zero-shot | 16 | 80.89 / 91.93 | 92.41 / 95.36 |

## Interpretation

Claude strict accuracy improves5pairs,declines2,ties1;anchored factF1 improves4,
declines3,ties1. FactTP/FP/FN433/114/135->420/122/148. Gains in empty-field/label/
record-sensitive strict metrics must not substitute for factual coverage: both
fewer matched facts and more unmatched facts occur in aggregate. Specific semantic
causes have not been independently audited against the PDF in this comparison.
ZS factF178.26->72.29%,FS77.09->78.94%. ZS12 loses28.21pp,ZS15 loses20.32pp;
FS16 loses4.38pp. Structured slower8/8,mean+53.90%. Input315485->317265,
completion38816->37728,reportedreasoning0both (does not prove absence of internal
thinking). Structured raw envelopes allClaude Platform on AWS/default,costUSD2.02362;
prompt-only actualprovider/cost not retained,so backend matching/cost changes
cannot be verified. No claim measured runtime is a pure model or decoder effect.

Sol improves4pairs/ties4/declines0 on both strict and anchored fact metrics,
meanruntime-8.61%. Claude pooled strict+4.36pp butfactF1-1.99pp;Sol+1.59pp/+5.90pp.
With Structured Output Claude has higher strict accuracy forsection11 butSol
higher overall anchored F1;do not present a universal model/strategy ranking.
No consistent cross-model benefit or harm from Structured Output. Sol is favorable;
Claude is a quality/runtime tradeoff depending on metric/strategy. Uniform
prompt-only remains defensible for a standardized comparison,not on the claim
that Structured Output necessarily worsens every model. Do not select output mode
per held-out section/result. A model-specific choice must be fixed from development
results before the main run and transparently reported as a different protocol.

One development document,one repetition,unverified prompt-only backend,effective
reasoning/sampling differences and schema placement changes limit causality and
generalization. Keep primary endpoint hierarchy; do not promote whichever metric
favors a preferred mode. Archived historical Sol404s separate from successes.

Evidence:summary.json,summarize.py,evidence.zip,manifest.json preserve Claude
responses/configs/reports. Sol evidence remains in sibling sol_abamectin_output_comparison_20261201.
