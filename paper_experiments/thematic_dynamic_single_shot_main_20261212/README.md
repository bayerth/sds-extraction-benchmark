# E4B dynamic Single-shot main run

Ten Paper SDSs, eleven thematic schemas, Gemma 4 E4B GGUF Q4_K_M,
PyMuPDF, reasoning Low, 131072 context, temperature 0, and a 32768
completion token cap. One response per case. The dynamic arm uses one
schema-matched desderman or PanReac example with its corresponding
reference. The Zero-shot arm uses the same base prompt and target input.

The 110 matched pairs consist of 70 archived Zero-shot and 20 archived
dynamic Single-shot responses, plus 40 new Zero-shot and 90 new dynamic
Single-shot calls. The preflight verified all 220 reconstructed requests,
all 90 raw response hashes and inputs, every example, and both reference
revisions. `reused.json` and `manifest.json` pin the earlier artifacts
without modifying them. Newly generated raw outputs and native reports
are stored separately under `real_runs/thematic-dynamic-single-shot-main-20261212/e4b/`.

Paired analysis scores both arms with R2-r5 references and scorer v7. For
continuity with the prompting pilot, it also scores all cases using the
original R2-r2 settings and checks the new native reports. It records
pooled and per-case mean content/fact F1, paired deltas, per-theme and
per-SDS results, schema validity, parse status and token usage. Empty
reference/prediction pair F1 remains undefined.

```bash
.venv/bin/python -u paper_experiments/thematic_dynamic_single_shot_main_20261212/run.py run
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_main_20261212/run.py status
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_main_20261212/analyze.py
```

## Completed results

All 110 pairs were completed and verified. The 130 new requests ran from
11:03 to 14:10 local time, with zero final API and parse failures. The 90
reused responses also parsed. R2-r5/v7 fact F1 changed from 56.49% to 64.43%
pooled and from 62.28% to 65.76% on the 104 defined pairs. Content F1
changed from 41.69% to 44.53% pooled and from 50.23% to 51.40% on the
same 104 pairs. The six remaining pairs had empty LGK predictions and
references, with undefined F1. Schema-valid outputs increased from
41/110 to 74/110. The fact counts changed from 833 TP, 589 FP, and 694 FN
to 920 TP, 409 FP, and 607 FN.

The largest mean paired fact gains were Firefighting (+13.98 pp), GHS
Classification (+13.89 pp) and First Aid (+9.54 pp). Safety-related
Properties had the largest mean paired fact decline (-8.10 pp). Handling
and Storage had higher pooled fact F1 with an approximately flat mean
paired result (-0.12 pp). The prompt's effect varies by theme and SDS.

The original R2-r2 scoring gives pooled content/fact F1 of 34.26/39.32%
for Zero-shot and 36.12/45.80% for Single-shot. Its paired mean changes
are -0.96/+2.10 pp for content/facts. The input token totals went from
1,321,957 to 1,380,977 (+4.46%). Recorded completion and reasoning totals
went from 174,867/106,819 to 162,130/113,059. Median request latency was
31.33 s and 64.98 s across separately run batches. The run operator reported
that the section-based Gemma 4 31B benchmark was running concurrently. The
latencies describe the observed sessions under those conditions. This
comparison uses ten paper SDSs, one model, and one observation per condition
and theme.

### By theme, R2-r5/v7

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| DE TRGS 510 Storage class | 100.00 → 100.00 | 100.00 → 100.00 | +0.00 | 0/4/0 | 9/10 → 9/10 |
| Identifiers | 63.06 → 70.97 | 63.06 → 70.97 | -3.57 | 3/1/6 | 9/10 → 10/10 |
| Physical Chemical Properties | 49.25 → 47.22 | 49.58 → 47.96 | +1.89 | 8/0/2 | 0/10 → 3/10 |
| Safety Related Properties | 27.93 → 21.82 | 27.31 → 21.43 | -8.10 | 3/1/6 | 3/10 → 6/10 |
| Accidental Release Measures | 45.76 → 34.53 | 61.54 → 63.49 | +1.55 | 6/0/4 | 5/10 → 8/10 |
| Firefighting Measures | 42.03 → 43.90 | 54.39 → 76.60 | +13.98 | 8/0/2 | 4/10 → 7/10 |
| First Aid Measures | 50.28 → 39.06 | 80.83 → 86.50 | +9.54 | 7/2/1 | 4/10 → 7/10 |
| GHS Classification | 41.63 → 55.14 | 41.90 → 55.71 | +13.89 | 7/0/3 | 4/10 → 8/10 |
| GHS Labeling | 45.52 → 61.82 | 60.53 → 76.16 | +8.03 | 4/3/3 | 1/10 → 3/10 |
| Handling and Storage | 24.27 → 19.53 | 47.09 → 57.14 | -0.12 | 3/2/5 | 1/10 → 7/10 |
| Personal Protection Measures | 24.73 → 47.01 | 72.73 → 73.40 | -0.87 | 4/2/4 | 1/10 → 6/10 |

### By SDS, R2-r5/v7

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Acetone_DE-EN_Roth_T906 | 56.80 → 58.68 | 66.46 → 73.89 | +3.96 | 6/1/4 | 5/11 → 8/11 |
| CarbonDioxide_EN_Linde | 48.24 → 52.00 | 59.93 → 75.81 | -0.29 | 5/1/5 | 4/11 → 8/11 |
| Chlorine_EN_Hach | 57.59 → 61.54 | 62.26 → 69.65 | +4.55 | 5/3/2 | 4/11 → 7/11 |
| EthanolBio_EN_Roche | 40.34 → 14.68 | 47.51 → 27.59 | -6.73 | 4/2/4 | 3/11 → 6/11 |
| Gasoline_EN_Phillips | 37.30 → 50.56 | 44.99 → 69.58 | +20.94 | 8/1/1 | 4/11 → 4/11 |
| Loctite406_DE_Henkel | 29.44 → 39.17 | 53.59 → 55.75 | +0.42 | 6/2/3 | 3/11 → 9/11 |
| Piryt_EN_AkzoNobel | 16.79 → 22.58 | 50.82 → 59.65 | +10.35 | 5/0/5 | 5/11 → 3/11 |
| SULFURIC_EN_Univar | 36.53 → 46.39 | 66.44 → 75.92 | +2.65 | 5/2/3 | 5/11 → 10/11 |
| Sodium_EN_Ricca | 52.53 → 54.00 | 57.14 → 57.85 | -5.32 | 4/0/6 | 4/11 → 9/11 |
| ecovio_PS1606_DE_BASF | 60.38 → 64.15 | 69.44 → 70.91 | +4.80 | 5/3/3 | 4/11 → 10/11 |

`results.json` contains both evaluation policies, case-level counts, schema findings,
and token usage. `paired_cases.csv` contains the v7 paired rows. `evidence.zip`
preserves the 220 raw responses and verified reports with SHA-256 checksums.
