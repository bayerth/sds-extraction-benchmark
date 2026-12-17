# V4 reasoning medium comparison

## 2026-11-21 — Completed V4 medium reasoning comparison

User reports medium completed. Saved reports confirm24 request keys for low and
medium,22 scored requests for none. All72 source result files are preserved:
none has2 API failures excluded from its field denominators (multimodal/zero-shot,
sections11 and12); low has0 API/parse failures; medium has0 API failures but1
non-API parse failure retained as a scored request. A fenced JSON parse is a
successful repair, not a parse failure. All stored schema_errors are empty;
medium's absent parsed output does not establish raw schema compliance.

Conditions: Qwen qwen/qwen3.8-27b, Abamectin, revised V4-d9e9a0f1, system-v1,
prompt-only, sections11/12/15/16 ×2 modes ×3 strategies, repetition0. All24
low/medium prompt hashes match. Reasoning labels follow user/run context;
source reasoning token totals low122609/medium111150, none0. No model calls or
rescoring. This completes the previously pending medium review, not an independent
final test or a V4a evaluation.

### Matched24 low versus medium

| Metric | Low | Medium |
| --- | ---: | ---: |
| Pooled field accuracy (%) | 64.92 | 52.14 |
| Request macro accuracy (%) | 63.75 | 58.74 |
| Mean runtime (s) | 484.75 | 468.29 |
| Stored completion tokens | 209285.00 | 198917.00 |

Medium loses12.77 percentage points pooled accuracy and5.01pp macro, while mean
runtime is only3.40% shorter (468.29s versus484.75s). Stored completion tokens
198917 versus209285 (-4.95%). No latency penalty from medium is evident in this
particular run; do not assume a higher effort setting always emits more tokens.
Runtime comparisons are observational, not a controlled server/cache benchmark.

### By section (six requests each, pooled fields)

| Section | Low % | Medium % | Low s | Medium s |
| --- | ---: | ---: | ---: | ---: |
| 11_TOXICOLOGICAL_INFORMATION | 74.74 | 48.90 | 833.38 | 748.75 |
| 12_ECOLOGICAL_INFORMATION | 38.69 | 41.25 | 483.88 | 466.01 |
| 15_REGULATORY_INFORMATION | 55.60 | 59.13 | 295.89 | 292.16 |
| 16_OTHER_INFORMATION | 79.32 | 79.89 | 325.86 | 366.23 |

Main regression: section11. PyMuPDF/zero-shot91.51→44.23%; multimodal/cot89.47→
45.11%; multimodal/zero-shot-cot91.15→61.09%. Medium PyMuPDF/cot is0% versus
low46.28% because the raw response is explanatory extraction prose/listing rather
than parseable final JSON (data=null, parse_status=failed). It starts "Let me
carefully extract Section 11..." and ends abruptly in a Method entry. Missing
finish/truncation evidence prevents establishing why final JSON was not produced;
do not assert a token-limit or timeout cause. The failure is not an SDK API error.

Excluding that SAME paired request from BOTH arms still yields66.9965% low versus
56.6962% medium over23 requests. Medium's overall loss is not only this failure.
Section15 improves slightly pooled55.60→59.13%, driven by multimodal/zero-shot
40.52→70.69%; PyMuPDF/zero-shot71.55→67.24% and zero-shot-cot71.55→68.10% regress.
Section12 and16 improve slightly overall. No monotonic improvement with effort.

### Fair none/low/medium comparison: common22 scored keys

| Arm | Pooled accuracy % | Request macro % | Mean s |
| --- | ---: | ---: | ---: |
| none | 71.27 | 63.07 | 280.66 |
| low | 64.77 | 64.51 | 462.66 |
| medium | 49.85 | 58.87 | 446.98 |

None is strongest on pooled field accuracy and fastest on the common22, while
low has a slightly higher request macro and substantially improves section15/
PyMuPDF. None also incurred2 API failures outside these common22: success-only
accuracy is not end-to-end reliability. Consequently low is a reasonable NEXT
V4a reasoning candidate if prioritizing source/structure adherence in section15,
but no universal reasoning sweet spot has been established. Medium is not
supported as the default candidate by this pilot. Choosing conditions and testing
on this same SDS is development, not independent validation. Exact generation/
server/input equivalence beyond saved metadata was not comprehensively verified.

Evidence: paper_experiments/qwen_v4_medium_20261121/ contains comparison.json
(available and common-key scopes; per-document single Abamectin, per-section,
mode, strategy,24 request pairs and failed-pair sensitivity), compare.py,
evidence.zip and manifest.json. Original source reports/results and current
schemas/references/templates are preserved with hashes. Snapshot reference bytes
do not prove historical annotation identity. No originals modified/deleted,
prompt/config changes, new model calls or Gemma runs. Gemma4B/31B tests planned
for today remain unverified/pending. Pre-submission cross-model output-mode
checks remain pending. User has not yet made a final reasoning selection.
