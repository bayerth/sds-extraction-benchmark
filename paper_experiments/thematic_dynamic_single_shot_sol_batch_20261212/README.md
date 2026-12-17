# GPT-6.2 Sol thematic dynamic Single-shot Batch

Ten Paper SDSs and all eleven thematic R2-r2 schemas with one full PyMuPDF
input per case, reasoning Low, and 32,768 maximum completion tokens. Each
Single-shot request includes the corresponding desderman or PanReac example.
The request uses direct OpenAI Chat Completions through the 24-hour Batch API.
Temperature, seed, and structured response format are omitted as in the
archived Sol control. The plan verifies the source input and system prompt
for each of the 70 reused Zero-shot answers. It binds 40 new Zero-shot and
110 new Single-shot requests. Both response arms use R2-r5 references and
scorer v7 for the paired comparison.

## Budget

Short-context Batch rates are USD 1 per million uncached input tokens and
USD 5 per million completion tokens, including reasoning tokens. The runner
reserves a conservative UTF-8 byte limit and the full completion-token cap
for each in-flight wave before submission. After each wave it charges the
recorded tokens at uncached rates and reserves against a USD 17.50 run cap.
The ECB reference rate of USD 1.0820 per EUR on 11 December gives about
EUR 16.17 for that cap before any applicable taxes, under the EUR 20 budget.
The reported token-based charge is conservative when cached input is billed
at a discount. Batch request latency is unavailable.

[OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-6.2-sol)
· [ECB reference rate](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261211.pdf)

```bash
.venv/bin/python -u paper_experiments/thematic_dynamic_single_shot_sol_batch_20261212/run.py run
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_sol_batch_20261212/run.py status
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_sol_batch_20261212/analyze.py
```

The `run` command resumes the saved Batch state and does not repeat
successfully imported outputs. Request and response provenance is in
`plan.json` and `real_runs/thematic-dynamic-single-shot-sol-batch-20261212/state.json`.

## Completed results

Both 75-request batches completed without errors. All 150 new answers
and 70 reused Zero-shot answers gave 110 verified pairs. The new requests
used Batch, and the 70 archived controls used the direct online endpoint.
All responses were schema-valid and parsed, with zero output-limit stops.
Six empty LGK pairs had undefined F1. Scoring used the released R2-r5/v7
policies for all pairs and reproduced all previously reported v7 case
scores for the 70 reused controls.

Pooled content/fact F1 changed from 67.42/83.45% to 69.32/84.13%.
Mean content F1 changed from 73.20% to 74.31% (+1.11 pp); mean fact F1
changed from 86.19% to 86.14% (-0.05 pp). Fact wins/ties/losses were
21/68/15 on 104 defined pairs. Firefighting had the largest mean paired
fact decline (-7.48 pp), and Physical/Chemical Properties the largest
gain (+2.24 pp). The four original themes gained +1.48 pp mean paired
fact F1. The seven added themes declined -1.00 pp, from a 94.86% mean
Zero-shot fact F1. The aggregate increase in pooled facts therefore
coexists with a near-flat mean across the defined pairs.

The 150 new calls reported 1,627,895 prompt tokens and 61,844 completion
tokens. Using uncached Batch prices for all of them gives USD 1.937115
(about EUR 1.79 before tax at the documented reference rate). The API
reported 281,618 cached prompt tokens, so the uncached calculation is
an upper estimate. Across the paired arms, including reused controls,
Single-shot increased input tokens from 1,141,905 to 1,193,935 (+4.56%).

Evidence includes `results.json`, `paired_cases.csv`, and the verified
`evidence.zip` archive of 220 raw answers, Batch output files, and state.
Batch IDs are `public-record-000001` and
`public-record-000002`.

### By theme

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses |
| --- | ---: | ---: | ---: | ---: |
| DE_TRGS_510_Storage_class | 100.00 → 100.00 | 100.00 → 100.00 | +0.00 | 0/4/0 |
| Identifiers | 77.19 → 77.19 | 77.19 → 77.19 | +0.77 | 1/8/1 |
| Physical_Chemical_Properties | 63.73 → 65.75 | 63.97 → 65.96 | +2.24 | 5/1/4 |
| Safety_Related_Properties | 65.49 → 67.07 | 64.74 → 65.89 | +2.12 | 4/2/4 |
| World_Accidental_Release_Measures | 62.96 → 66.67 | 87.30 → 90.48 | +1.74 | 1/9/0 |
| World_Firefighting_Measures | 73.97 → 73.83 | 94.51 → 86.92 | -7.48 | 0/6/4 |
| World_First_Aid_Measures | 61.54 → 71.56 | 97.56 → 98.05 | +1.00 | 1/9/0 |
| World_GHS_Classification | 73.13 → 73.91 | 72.34 → 74.04 | +0.78 | 4/5/1 |
| World_GHS_Labeling | 79.71 → 81.48 | 94.25 → 95.91 | +1.01 | 4/6/0 |
| World_Handling_and_Storage | 56.95 → 56.95 | 96.97 → 96.97 | +0.00 | 0/10/0 |
| World_Personal_Protection_Measures | 64.00 → 62.16 | 98.66 → 98.31 | -2.67 | 1/8/1 |

### By SDS

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses |
| --- | ---: | ---: | ---: | ---: |
| SDS_Acetone_DE-EN_Roth_T906 | 74.91 → 75.86 | 85.47 → 87.16 | +1.02 | 2/8/1 |
| SDS_CarbonDioxide_EN_Linde | 56.59 → 58.63 | 82.82 → 84.97 | +0.11 | 2/8/1 |
| SDS_Chlorine_EN_Hach | 75.86 → 73.95 | 80.31 → 78.46 | -0.25 | 2/6/2 |
| SDS_EthanolBio_EN_Roche | 87.31 → 87.31 | 94.05 → 92.86 | -2.00 | 0/9/1 |
| SDS_Gasoline_EN_Phillips | 63.93 → 71.01 | 79.32 → 84.44 | +4.30 | 5/3/2 |
| SDS_Loctite406_DE_Henkel | 55.94 → 53.53 | 77.74 → 75.46 | +0.61 | 2/8/1 |
| SDS_Piryt_EN_AkzoNobel | 53.52 → 63.48 | 86.22 → 87.13 | +0.78 | 3/6/1 |
| SDS_SULFURIC_EN_Univar | 59.80 → 60.70 | 86.72 → 85.38 | -2.14 | 2/7/1 |
| SDS_Sodium_EN_Ricca | 80.70 → 76.11 | 84.89 → 81.16 | -3.87 | 0/7/3 |
| SDS_ecovio_PS1606_DE_BASF | 71.11 → 71.51 | 77.55 → 77.87 | +0.70 | 3/6/2 |
