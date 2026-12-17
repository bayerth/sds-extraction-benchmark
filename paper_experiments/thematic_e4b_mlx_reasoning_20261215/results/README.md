# Gemma 4 E4B thematic Zero-shot reasoning comparison

Ten Paper SDSs and eleven themes crossed with PyMuPDF and 150 dpi page images. Both fresh Zero-shot arms ran on the same Gemma 4 E4B MLX 4-bit variant. Each mode contains 110 responses per effort. Each pair shares the R2-r2 system prompt and document input. R2-r5 references and thematic scorer v7 apply to both conditions. All requests used a 131,072-token context, temperature 0 and a 32,768-token completion limit. Results below show Low → None. Schema-valid counts include all retained answers. F1 is undefined when both predictions and references are empty.

| mode | Pairs | Defined fact pairs | Mean fact F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Schema valid |
| --- | --- | --- | --- | --- | --- | --- |
| All | 220 | 208 | 41.40 → 31.65 | 38.61 → 26.81 | -9.75 | 183 → 158 |
| Text | 110 | 104 | 52.46 → 43.47 | 49.19 → 36.07 | -8.99 | 91 → 70 |
| Images | 110 | 104 | 30.35 → 19.83 | 26.32 → 14.33 | -10.51 | 92 → 88 |

The LM Studio load configuration matched the fresh MLX Low controls on 220/220 pairs. All 220 None responses recorded zero reasoning tokens and all 220 Low responses reported positive counts. The native API may omit token details when none are reported. Latencies describe sessions that ran at different times and under potentially different load.

| Input | Prompt tokens | Completion tokens | Reasoning tokens | Median seconds | Mean content F1 (%) | Parse failures |
| --- | --- | --- | --- | --- | --- | --- |
| All | 1552505 → 1552065 | 317563 → 81998 | 239290 → 0 | 24.14 → 9.29 | 33.52 → 26.71 | 0 → 0 |
| Text | 1321957 → 1321737 | 161177 → 51306 | 115683 → 0 | 24.91 → 10.51 | 42.05 → 35.12 | 0 → 0 |
| Images | 230548 → 230328 | 156386 → 30692 | 123607 → 0 | 23.37 → 8.94 | 24.99 → 18.30 | 0 → 0 |

## Paired contrasts

Pointwise 95% intervals use 20,000 case-weighted bootstrap resamples of the ten SDSs (NumPy seed 20261213). Differences are None minus Low in percentage points. The run has one observation per condition.

| Input | Metric | Pairs | Mean Δ | 95% interval | Wins / ties / losses |
| --- | --- | --- | --- | --- | --- |
| All | fact | 208 | -9.75 | [-15.08, -3.35] | 54 / 47 / 107 |
| All | content | 208 | -6.81 | [-10.94, -2.84] | 53 / 63 / 92 |
| All | valid | 220 | -11.36 | [-18.64, -4.09] | 21 / 153 / 46 |
| Text | fact | 104 | -8.99 | [-13.77, -2.46] | 34 / 19 / 51 |
| Text | content | 104 | -6.93 | [-10.18, -3.63] | 34 / 25 / 45 |
| Text | valid | 110 | -19.09 | [-30.00, -8.18] | 11 / 67 / 32 |
| Images | fact | 104 | -10.51 | [-18.57, -3.35] | 20 / 28 / 56 |
| Images | content | 104 | -6.69 | [-13.95, -1.22] | 19 / 38 / 47 |
| Images | valid | 110 | -3.64 | [-10.91, +3.64] | 10 / 86 / 14 |

### All by doc

| doc | Pairs | Defined fact pairs | Mean fact F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Schema valid |
| --- | --- | --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 22 | 22 | 47.17 → 29.93 | 45.06 → 24.84 | -17.24 | 21 → 15 |
| SDS_CarbonDioxide_EN_Linde | 22 | 22 | 48.95 → 34.59 | 44.40 → 30.21 | -14.36 | 20 → 16 |
| SDS_Chlorine_EN_Hach | 22 | 20 | 62.36 → 37.62 | 58.82 → 36.22 | -24.74 | 22 → 18 |
| SDS_EthanolBio_EN_Roche | 22 | 20 | 39.76 → 35.07 | 23.79 → 19.57 | -4.69 | 14 → 13 |
| SDS_Gasoline_EN_Phillips | 22 | 20 | 33.37 → 21.60 | 33.41 → 23.36 | -11.77 | 18 → 16 |
| SDS_Loctite406_DE_Henkel | 22 | 22 | 34.56 → 26.38 | 29.70 → 17.37 | -8.18 | 13 → 15 |
| SDS_Piryt_EN_AkzoNobel | 22 | 20 | 36.48 → 23.51 | 35.24 → 22.68 | -12.97 | 16 → 16 |
| SDS_SULFURIC_EN_Univar | 22 | 20 | 50.57 → 39.34 | 56.52 → 42.13 | -11.23 | 21 → 17 |
| SDS_Sodium_EN_Ricca | 22 | 20 | 28.15 → 42.41 | 34.08 → 34.81 | +14.26 | 19 → 13 |
| SDS_ecovio_PS1606_DE_BASF | 22 | 22 | 32.84 → 26.94 | 32.47 → 30.61 | -5.90 | 19 → 19 |

### All by theme

| theme | Pairs | Defined fact pairs | Mean fact F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Schema valid |
| --- | --- | --- | --- | --- | --- | --- |
| DE_TRGS_510_Storage_class | 20 | 8 | 54.17 → 54.17 | 66.67 → 66.67 | +0.00 | 20 → 20 |
| Identifiers | 20 | 20 | 69.40 → 61.86 | 70.51 → 64.86 | -7.54 | 20 → 20 |
| Physical_Chemical_Properties | 20 | 20 | 26.82 → 18.93 | 23.54 → 17.37 | -7.89 | 11 → 6 |
| Safety_Related_Properties | 20 | 20 | 4.86 → 8.45 | 5.13 → 8.33 | +3.59 | 16 → 13 |
| World_Accidental_Release_Measures | 20 | 20 | 45.55 → 36.90 | 41.80 → 36.13 | -8.65 | 17 → 17 |
| World_Firefighting_Measures | 20 | 20 | 41.06 → 26.50 | 39.39 → 25.00 | -14.56 | 17 → 15 |
| World_First_Aid_Measures | 20 | 20 | 65.95 → 28.09 | 61.98 → 22.50 | -37.87 | 18 → 8 |
| World_GHS_Classification | 20 | 20 | 24.35 → 25.90 | 26.61 → 17.97 | +1.55 | 15 → 12 |
| World_GHS_Labeling | 20 | 20 | 53.46 → 48.36 | 62.63 → 55.16 | -5.10 | 16 → 15 |
| World_Handling_and_Storage | 20 | 20 | 28.18 → 23.42 | 18.03 → 17.94 | -4.76 | 16 → 18 |
| World_Personal_Protection_Measures | 20 | 20 | 49.29 → 29.12 | 48.14 → 26.00 | -20.17 | 17 → 14 |

### Text by doc

| doc | Pairs | Defined fact pairs | Mean fact F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Schema valid |
| --- | --- | --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 11 | 11 | 52.61 → 39.74 | 45.27 → 29.30 | -12.87 | 11 → 6 |
| SDS_CarbonDioxide_EN_Linde | 11 | 11 | 69.31 → 51.67 | 62.28 → 42.90 | -17.63 | 10 → 7 |
| SDS_Chlorine_EN_Hach | 11 | 10 | 65.43 → 55.65 | 61.54 → 50.24 | -9.78 | 11 → 9 |
| SDS_EthanolBio_EN_Roche | 11 | 10 | 37.80 → 34.61 | 23.58 → 21.26 | -3.19 | 7 → 5 |
| SDS_Gasoline_EN_Phillips | 11 | 10 | 52.98 → 37.96 | 49.09 → 35.80 | -15.02 | 8 → 7 |
| SDS_Loctite406_DE_Henkel | 11 | 11 | 51.16 → 36.98 | 42.51 → 24.42 | -14.18 | 6 → 7 |
| SDS_Piryt_EN_AkzoNobel | 11 | 10 | 46.07 → 31.01 | 47.49 → 29.80 | -15.07 | 8 → 6 |
| SDS_SULFURIC_EN_Univar | 11 | 10 | 67.25 → 54.40 | 74.67 → 57.49 | -12.85 | 11 → 7 |
| SDS_Sodium_EN_Ricca | 11 | 10 | 31.80 → 47.97 | 40.35 → 38.10 | +16.16 | 10 → 6 |
| SDS_ecovio_PS1606_DE_BASF | 11 | 11 | 48.94 → 44.79 | 43.60 → 48.11 | -4.16 | 9 → 10 |

### Text by theme

| theme | Pairs | Defined fact pairs | Mean fact F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Schema valid |
| --- | --- | --- | --- | --- | --- | --- |
| DE_TRGS_510_Storage_class | 10 | 4 | 91.67 → 91.67 | 93.33 → 93.33 | +0.00 | 10 → 10 |
| Identifiers | 10 | 10 | 79.17 → 72.40 | 78.57 → 77.50 | -6.77 | 10 → 10 |
| Physical_Chemical_Properties | 10 | 10 | 24.98 → 25.87 | 22.63 → 22.84 | +0.89 | 4 → 2 |
| Safety_Related_Properties | 10 | 10 | 6.27 → 16.90 | 6.06 → 15.09 | +10.62 | 7 → 3 |
| World_Accidental_Release_Measures | 10 | 10 | 61.45 → 55.70 | 58.24 → 50.74 | -5.75 | 8 → 7 |
| World_Firefighting_Measures | 10 | 10 | 63.30 → 40.26 | 60.87 → 34.31 | -23.04 | 10 → 7 |
| World_First_Aid_Measures | 10 | 10 | 83.11 → 35.66 | 79.58 → 27.20 | -47.45 | 8 → 3 |
| World_GHS_Classification | 10 | 10 | 33.41 → 28.71 | 37.21 → 22.52 | -4.70 | 9 → 6 |
| World_GHS_Labeling | 10 | 10 | 63.69 → 61.61 | 77.20 → 75.22 | -2.08 | 9 → 7 |
| World_Handling_and_Storage | 10 | 10 | 30.37 → 33.32 | 22.28 → 25.00 | +2.95 | 8 → 9 |
| World_Personal_Protection_Measures | 10 | 10 | 63.13 → 44.99 | 62.41 → 39.27 | -18.14 | 8 → 6 |

### Images by doc

| doc | Pairs | Defined fact pairs | Mean fact F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Schema valid |
| --- | --- | --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 11 | 11 | 41.73 → 20.12 | 44.84 → 19.05 | -21.61 | 10 → 9 |
| SDS_CarbonDioxide_EN_Linde | 11 | 11 | 28.60 → 17.51 | 24.91 → 12.73 | -11.09 | 10 → 9 |
| SDS_Chlorine_EN_Hach | 11 | 10 | 59.29 → 19.59 | 55.87 → 19.89 | -39.69 | 11 → 9 |
| SDS_EthanolBio_EN_Roche | 11 | 10 | 41.73 → 35.54 | 24.00 → 17.48 | -6.19 | 7 → 8 |
| SDS_Gasoline_EN_Phillips | 11 | 10 | 13.77 → 5.23 | 13.05 → 4.68 | -8.53 | 10 → 9 |
| SDS_Loctite406_DE_Henkel | 11 | 11 | 17.95 → 15.78 | 12.84 → 7.44 | -2.17 | 7 → 8 |
| SDS_Piryt_EN_AkzoNobel | 11 | 10 | 26.90 → 16.02 | 20.65 → 11.59 | -10.88 | 8 → 10 |
| SDS_SULFURIC_EN_Univar | 11 | 10 | 33.89 → 24.28 | 34.92 → 23.53 | -9.61 | 10 → 10 |
| SDS_Sodium_EN_Ricca | 11 | 10 | 24.50 → 36.85 | 27.52 → 30.89 | +12.35 | 9 → 7 |
| SDS_ecovio_PS1606_DE_BASF | 11 | 11 | 16.75 → 9.10 | 19.21 → 10.00 | -7.65 | 10 → 9 |

### Images by theme

| theme | Pairs | Defined fact pairs | Mean fact F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Schema valid |
| --- | --- | --- | --- | --- | --- | --- |
| DE_TRGS_510_Storage_class | 10 | 4 | 16.67 → 16.67 | 22.22 → 22.22 | +0.00 | 10 → 10 |
| Identifiers | 10 | 10 | 59.63 → 51.32 | 61.11 → 50.00 | -8.31 | 10 → 10 |
| Physical_Chemical_Properties | 10 | 10 | 28.65 → 11.98 | 24.60 → 10.82 | -16.66 | 7 → 4 |
| Safety_Related_Properties | 10 | 10 | 3.44 → 0.00 | 4.08 → 0.00 | -3.44 | 9 → 10 |
| World_Accidental_Release_Measures | 10 | 10 | 29.66 → 18.10 | 22.91 → 15.54 | -11.56 | 9 → 10 |
| World_Firefighting_Measures | 10 | 10 | 18.82 → 12.74 | 15.22 → 11.83 | -6.08 | 7 → 8 |
| World_First_Aid_Measures | 10 | 10 | 48.80 → 20.51 | 41.25 → 15.71 | -28.28 | 10 → 5 |
| World_GHS_Classification | 10 | 10 | 15.29 → 23.08 | 15.13 → 11.43 | +7.79 | 6 → 6 |
| World_GHS_Labeling | 10 | 10 | 43.23 → 35.11 | 44.53 → 30.32 | -8.11 | 7 → 8 |
| World_Handling_and_Storage | 10 | 10 | 25.98 → 13.51 | 12.78 → 7.43 | -12.47 | 8 → 9 |
| World_Personal_Protection_Measures | 10 | 10 | 35.44 → 13.25 | 32.65 → 8.13 | -22.20 | 9 → 8 |

## Scorer v7 reference-count sensitivity

The original v7 outputs are reported for every pair. In the Linde CO₂ image classification case, the legacy four-theme adapter treats the regulatory-framework string list as records when the prediction supplies a list of objects. The same reference therefore contributes six facts under None and five under Low. This scorer behavior caused the frozen runner's post-run pairing assertion to fail. The offline replay verifies matching inputs and retains the original scores. An additional calculation excludes that pair.

- All, 207 defined pairs. None minus Low -9.67 pp [-15.01, -3.28].
- Images, 103 defined pairs. None minus Low -10.36 pp [-18.49, -3.16].

[Case ledger](cases.csv) · [Contrasts](contrasts.csv) · [By SDS](by_doc.csv) · [By theme](by_theme.csv) · [Sensitivity](sensitivity.csv) · [Evidence hashes](sources.json).
