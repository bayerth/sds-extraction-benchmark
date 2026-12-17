# GPT-6.1 Sol output-format comparison on Abamectin

2026-12-01. Eight matched successful requests per arm: one development SDS,
sections 11/12/15/16, zero-shot and few-shot, one repetition, V5a/system-v1,
PyMuPDF, requested low reasoning, temperature 0, output cap 16384, timeout 1800.
No explicit tier or provider restrictions. Configs differ only in output mode
and config/output paths. Input length, converter and example provenance match
all pairs. Unicode-preserved-v1; strict record-aligned-sentence-presence-v4 and
anchored-reference-facts-v3. Existing evaluations used, no new model calls/scoring.

| Metric | Prompt-only | Structured |
| --- | ---: | ---: |
| Successful responses | 8/8 | 8/8 |
| Raw JSON/schema valid (independent offline validation) | 8/8 | 8/8 |
| Pooled field accuracy | 87.65% | 89.24% |
| Equal-request macro field accuracy | 87.62% | 88.87% |
| Pooled normalized field EM | 76.28% | 80.97% |
| Anchored fact micro F1 | 78.02% | 83.92% |
| Anchored fact macro F1 | 82.06% | 87.83% |
| Mean seconds | 47.50 | 43.41 |
| Input tokens total | 177319 | 172909 |
| Completion tokens total | 24503 | 21870 |
| Reasoning tokens total | 22 | 0 |

Fact TP/FP/FN: 433/109/135 ->467/78/101. For both field accuracy and fact F1,
4 pairs improve,4 tie,0 decline. Structured is faster in6pairs,slower in2.
Mean runtime -8.61%,input tokens -2.49%,completion tokens -10.75%.
Pooled denominators differ with output records; macro is reported separately.
Strict-report fact_f1 is a DIFFERENT measure from anchored-reference-facts-v3;
use fact_based_runs.csv for the anchored metric above.

## Per-pair anchored fact F1

| Strategy | Section | Prompt-only | Structured |
| --- | --- | ---: | ---: |
| few-shot | 11 | 46.70% | 52.86% |
| few-shot | 12 | 94.74% | 97.33% |
| few-shot | 15 | 75.68% | 94.74% |
| few-shot | 16 | 97.37% | 97.37% |
| zero-shot | 11 | 65.77% | 84.07% |
| zero-shot | 12 | 81.54% | 81.54% |
| zero-shot | 15 | 94.74% | 94.74% |
| zero-shot | 16 | 100.00% | 100.00% |

## Interpretation and limitations

This pilot contradicts a blanket claim that Structured Output harms extraction
across models. It is a promising option for Sol, not proof of universal superiority.
One development SDS and one repetition cannot establish generalization or isolate
sampling variability. Low is requested, not an equal/effective reasoning budget:
saved reasoning usage22vs0. Schema moves from textual prompt to API response_format,
so comparison includes instruction placement and is not decoder-only causality.
No new source/PDF semantic audit: scores depend on existing references/evaluators.

Structured raw API payloads confirm OpenAI/default, total reported costUSD0.6509605.
Prompt-only raw API envelopes/costs are not retained, so actual tier/provider and
billing cannot be equally verified; no empirical cost-saving claim. Earlier404
attempts are separate routing failures, archived in the prior package, excluded
from these successful content pairs. No historical evidence overwritten.

Evidence: summary.json, summarize.py, manifest.json and evidence.zip preserve
saved results, run/config metadata and evaluations. Original failed-run archive:
../sol_abamectin_output_pair_20261201/evidence.zip.
