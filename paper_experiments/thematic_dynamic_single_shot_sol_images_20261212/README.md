# GPT-6.2 Sol thematic dynamic Single-shot image Batch

Ten Paper SDSs and eleven thematic R2-r2 schemas, one response per case,
with all 148 PDF pages rendered as JPEG at 150 dpi and sent at `detail: high`.
Both prompt variants receive identical page images for each SDS. Each
Single-shot request includes the corresponding desderman or PanReac example.
The 220 system prompt hashes match the thematic text run. The same Sol
configuration is used for both arms on direct OpenAI Chat Completions Batch,
with reasoning Low and 32,768 completion tokens. The 70 reused Zero-shot
controls came from the earlier online Sol image run with the same PDF
source, render settings, model and prompt hashes. The 150 new requests
complete 40 missing Zero-shot and 110 Single-shot cells.

## Batch plan and budget

Batch files are limited to 145 MB to keep within the provider's 200 MB
limit. Frozen JPEG hashes and `request_texts.jsonl` reproduce the exact
request bodies. The old online image usage suggests a total of roughly
USD 6.28 for the 150 new calls at uncached Batch prices. The runner caps
image spend at USD 15.56, preserving the original EUR 20 envelope after
the measured USD 1.94 upper estimate for the Sol text run. It reserves
per wave using a 6,000-token allowance per page, larger than the observed
usage per page in the 70 controls, plus system text bytes and the full
completion cap. Each collected wave updates the estimate using reported
usage. The reserve uses USD 1 per million uncached input tokens and
USD 5 per million completion tokens, including reasoning tokens.

[OpenAI Batch guide](https://developers.openai.com/api/docs/guides/batch#rate-limits)
· [OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

```bash
.venv/bin/python -u paper_experiments/thematic_dynamic_single_shot_sol_images_20261212/run_images.py run
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_sol_images_20261212/run_images.py status
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_sol_images_20261212/analyze_images.py
```

The `run` command resumes the saved Batch state. `plan.json` pins the inputs,
model settings and reused responses. Batch state and outputs are in
`real_runs/thematic-dynamic-single-shot-sol-images-20261212/`. Paired scoring
uses R2-r5 references and scorer v7 for both prompt variants.

## Completed results

All five batches completed, with 21, 30, 25, 34, and 40 new answers.
The 150 new responses and 70 reused online controls complete 110 paired
cases. All responses parsed with no API failures or output-limit stops.
Schema-valid answers were 110/110 for Zero-shot and 109/110 for Single-shot.
The Single-shot Linde physical/chemical response used a list in the scalar
`Status_Text` field. Six empty LGK pairs had undefined F1. Scoring used
R2-r5/v7 for both arms and reproduced the published scores for the 70
reused controls.

Pooled content/fact F1 changed from 70.25/84.67% to 70.19/84.57%.
Mean content F1 changed from 75.46% to 74.97% (-0.49 pp); mean fact F1
changed from 87.50% to 86.70% (-0.80 pp). Fact wins/ties/losses were
17/74/13 for the 104 defined pairs. Firefighting mean paired fact F1 fell
by 8.92 pp across five losses. PPE fell by 10.00 pp due to the sole changed
case, Roche (100% to 0%). A bounded diagnostic removes the extra
`R2 (C)/SR (C)` element from 11 Roche Single-shot `Source_Headings` lists
on a copy and restores 12/12 fact matches. The native result retains
all source scopes. Safety-related Properties had the largest mean paired
fact improvement (+3.02 pp).

Relative to the matched Sol text run, page images increase pooled fact F1
from 83.45% to 84.67% for Zero-shot and from 84.13% to 84.57% for Single-shot.
Those image-versus-text differences use the same cases and reference scoring.
The prompt effect within images is near-flat on pooled F1 and negative on
the equal-pair mean. Each cell has one observation.

New Batch usage was 5,981,690 prompt tokens and 61,609 completion tokens.
Applying uncached Batch prices to all new calls gives USD 6.289735, about
EUR 5.81 before tax at USD 1.0820 per EUR. The API reported 368,364 cached
prompt tokens. The combined uncached upper estimate across Sol text and
image batches is USD 8.226850 (about EUR 7.60 before tax). Including the
reused controls, input tokens change from 4,334,688 to 4,386,718 (+1.20%)
for dynamic Single-shot relative to image Zero-shot.

`results.json` and `paired_cases.csv` contain the case scores and counts.
`evidence.zip` holds 220 raw answers, the returned Batch files and state,
frozen request texts, plan, and all 148 JPEG images with verified checksums.

### By theme

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses |
| --- | ---: | ---: | ---: | ---: |
| DE_TRGS_510_Storage_class | 100.00 → 100.00 | 100.00 → 100.00 | +0.00 | 0/4/0 |
| Identifiers | 77.19 → 76.52 | 77.19 → 76.52 | -0.57 | 0/9/1 |
| Physical_Chemical_Properties | 64.17 → 64.86 | 64.41 → 65.29 | +1.44 | 5/4/1 |
| Safety_Related_Properties | 70.77 → 72.38 | 68.84 → 71.21 | +3.02 | 4/3/3 |
| World_Accidental_Release_Measures | 68.57 → 71.15 | 89.68 → 90.48 | +2.50 | 1/9/0 |
| World_Firefighting_Measures | 80.27 → 75.68 | 96.20 → 89.45 | -8.92 | 0/5/5 |
| World_First_Aid_Measures | 70.64 → 71.56 | 97.07 → 98.05 | +1.45 | 2/8/0 |
| World_GHS_Classification | 75.68 → 80.89 | 74.78 → 80.52 | +0.46 | 2/7/1 |
| World_GHS_Labeling | 84.91 → 86.12 | 98.04 → 99.15 | +2.24 | 2/8/0 |
| World_Handling_and_Storage | 56.95 → 56.95 | 94.71 → 94.44 | +0.02 | 1/8/1 |
| World_Personal_Protection_Measures | 60.99 → 50.45 | 98.66 → 90.60 | -10.00 | 0/9/1 |

### By SDS

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses |
| --- | ---: | ---: | ---: | ---: |
| SDS_Acetone_DE-EN_Roth_T906 | 78.03 → 77.10 | 87.46 → 87.83 | -0.50 | 2/7/2 |
| SDS_CarbonDioxide_EN_Linde | 58.30 → 58.96 | 82.66 → 82.52 | -0.21 | 2/7/2 |
| SDS_Chlorine_EN_Hach | 76.92 → 78.95 | 80.16 → 82.07 | +0.59 | 1/9/0 |
| SDS_EthanolBio_EN_Roche | 87.31 → 80.50 | 94.05 → 86.31 | -9.50 | 1/7/2 |
| SDS_Gasoline_EN_Phillips | 67.23 → 71.35 | 80.96 → 83.94 | +2.18 | 3/7/0 |
| SDS_Loctite406_DE_Henkel | 57.04 → 55.68 | 77.91 → 76.60 | -1.96 | 0/8/3 |
| SDS_Piryt_EN_AkzoNobel | 65.74 → 66.20 | 88.84 → 89.20 | +0.24 | 1/9/0 |
| SDS_SULFURIC_EN_Univar | 62.00 → 63.59 | 88.89 → 89.07 | -0.44 | 3/5/2 |
| SDS_Sodium_EN_Ricca | 77.48 → 79.63 | 85.51 → 87.41 | +2.24 | 2/8/0 |
| SDS_ecovio_PS1606_DE_BASF | 73.86 → 73.86 | 79.84 → 79.84 | -0.64 | 2/7/2 |
