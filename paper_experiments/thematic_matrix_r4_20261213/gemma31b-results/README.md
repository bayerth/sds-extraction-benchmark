# Gemma 4 31B thematic R4 results

Completed 2026-12-14.

All 660 response cells cover ten Paper SDSs and eleven themes. The 440 new responses were joined with 220 archived text controls. Gemma 4 31B ran locally in GGUF Q4_K_M with 131,072 context tokens, Low reasoning, temperature 0 and a 32,768-token output limit. The inputs were full PyMuPDF text or all pages as 150 dpi images. Generation used thematic R2-r2 system-v1 prompts and scoring used R2-r5/v7. ZS is Zero-shot, SS a dynamic same-theme Single-shot and CoT Zero-shot with a reasoning instruction. Each cell has one retained response. All terminal responses parsed and no terminal API errors remained. Earlier API failures recovered on resume. Empty prediction/reference pairs contribute to validity and leave F1 undefined.

| Input | Prompt | Defined | Mean content F1 (%) | Mean fact F1 (%) | Pooled fact F1 (%) | Schema valid | Median seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Text | ZS | 104 | 70.71 | 80.98 | 78.25 | 110/110 | 230.8 |
| Text | SS | 104 | 69.66 | 83.13 | 81.55 | 110/110 | 159.9 |
| Text | CoT | 104 | 71.09 | 81.34 | 78.76 | 109/110 | 162.8 |
| Images | ZS | 104 | 70.55 | 83.06 | 82.92 | 110/110 | 223.9 |
| Images | SS | 104 | 71.67 | 82.16 | 80.22 | 110/110 | 219.3 |
| Images | CoT | 104 | 70.67 | 82.76 | 81.01 | 109/110 | 228.0 |

## Paired contrasts

Differences below are in percentage points. The percentile intervals use 20,000 paired, case-weighted bootstrap resamples of the ten whole documents, with seed 20261213.

| Group | Fact F1 contrast | Pairs | Change | 95% interval | Wins / ties / losses |
| --- | --- | --- | --- | --- | --- |
| Text | SS-ZS | 104 | +2.15 | [-2.64, +6.97] | 36 / 43 / 25 |
| Text | CoT-ZS | 104 | +0.35 | [-1.96, +3.29] | 20 / 62 / 22 |
| Text | CoT-SS | 104 | -1.80 | [-5.86, +1.91] | 24 / 45 / 35 |
| Images | SS-ZS | 104 | -0.90 | [-3.44, +1.21] | 41 / 36 / 27 |
| Images | CoT-ZS | 104 | -0.30 | [-2.57, +1.80] | 28 / 51 / 25 |
| Images | CoT-SS | 104 | +0.60 | [-2.61, +3.93] | 28 / 43 / 33 |
| ZS | Images-Text | 104 | +2.08 | [-1.84, +5.95] | 32 / 41 / 31 |
| SS | Images-Text | 104 | -0.97 | [-3.85, +1.99] | 25 / 51 / 28 |
| CoT | Images-Text | 104 | +1.42 | [-1.06, +4.00] | 29 / 47 / 28 |
| All | 31B-E4B | 624 | +20.82 | [+17.14, +24.82] | 416 / 103 / 105 |
| All | 31B-Sol | 624 | -4.62 | [-7.51, -2.28] | 160 / 235 / 229 |
| All | 31B-Carbon | 624 | -6.90 | [-9.45, -4.34] | 123 / 239 / 262 |

| Model | Defined / stored | Mean fact F1 (%) | Pooled fact F1 (%) | Schema valid |
| --- | --- | --- | --- | --- |
| E4B | 624/660 | 61.42 | 57.07 | 305/660 |
| 31B | 624/660 | 82.24 | 80.45 | 658/660 |
| Sol | 624/660 | 86.86 | 84.49 | 659/660 |
| Carbon | 624/660 | 89.14 | 88.30 | 660/660 |

## Mean fact F1 by SDS (%)

| SDS | Text ZS | Text SS | Text CoT | Images ZS | Images SS | Images CoT |
| --- | --- | --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 81.52 | 78.22 | 79.67 | 85.51 | 75.76 | 86.84 |
| SDS_CarbonDioxide_EN_Linde | 78.41 | 93.19 | 79.15 | 88.53 | 85.41 | 87.49 |
| SDS_Chlorine_EN_Hach | 82.75 | 85.84 | 82.35 | 83.20 | 84.88 | 84.66 |
| SDS_EthanolBio_EN_Roche | 89.76 | 82.05 | 85.90 | 83.48 | 84.50 | 83.10 |
| SDS_Gasoline_EN_Phillips | 70.80 | 77.74 | 74.65 | 81.63 | 80.35 | 73.77 |
| SDS_Loctite406_DE_Henkel | 78.06 | 84.23 | 75.51 | 78.13 | 78.21 | 79.10 |
| SDS_Piryt_EN_AkzoNobel | 83.64 | 81.22 | 79.68 | 84.67 | 88.47 | 79.94 |
| SDS_SULFURIC_EN_Univar | 85.25 | 89.37 | 88.73 | 85.19 | 85.11 | 90.83 |
| SDS_Sodium_EN_Ricca | 68.19 | 78.66 | 79.06 | 77.67 | 74.28 | 75.49 |
| SDS_ecovio_PS1606_DE_BASF | 90.96 | 80.46 | 88.86 | 82.36 | 85.04 | 85.56 |

## Mean fact F1 by theme (%)

| theme | Text ZS | Text SS | Text CoT | Images ZS | Images SS | Images CoT |
| --- | --- | --- | --- | --- | --- | --- |
| DE_TRGS_510_Storage_class | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 | 100.00 |
| Identifiers | 83.20 | 83.14 | 82.71 | 85.26 | 84.73 | 83.30 |
| Physical_Chemical_Properties | 73.61 | 76.72 | 71.87 | 69.99 | 74.92 | 75.83 |
| Safety_Related_Properties | 72.90 | 83.55 | 81.73 | 74.92 | 84.42 | 72.73 |
| World_Accidental_Release_Measures | 86.96 | 87.10 | 68.88 | 83.82 | 93.26 | 85.39 |
| World_Firefighting_Measures | 77.51 | 83.36 | 81.94 | 79.20 | 73.76 | 74.63 |
| World_First_Aid_Measures | 90.33 | 95.36 | 94.12 | 95.44 | 94.11 | 92.99 |
| World_GHS_Classification | 82.70 | 85.42 | 79.05 | 73.86 | 93.88 | 79.05 |
| World_GHS_Labeling | 85.05 | 80.60 | 85.05 | 84.46 | 84.37 | 87.46 |
| World_Handling_and_Storage | 91.01 | 59.55 | 91.55 | 94.69 | 52.89 | 87.77 |
| World_Personal_Protection_Measures | 58.96 | 89.78 | 68.98 | 82.18 | 78.11 | 81.53 |

The separate section runner was active at 70 archived Text ZS request starts and 69 ends. It was idle at both checks for the 440 new 31B calls. The latencies describe these sessions. The pointwise intervals reflect sensitivity to the sampled SDSs. They do not account for repeated generation, reference uncertainty or multiple comparisons.

[Case ledger](cases.csv) · [Summary](summary.csv) · [Contrasts](contrasts.csv) · [By SDS](by_doc.csv) · [By theme](by_theme.csv) · [Evidence hashes](sources.json)
