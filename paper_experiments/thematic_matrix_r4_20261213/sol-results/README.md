# Preliminary Sol CoT comparison

2026-12-14

All 80 new OpenAI Batch responses cover ten SDSs, four themes and both input modes. The four themes are identifiers, GHS classification, physical and chemical properties, and safety-related properties. The eleven-theme comparison combines these with 580 archived Sol responses, including the seven remaining CoT themes. ZS denotes zero-shot, SS a single demonstration and CoT zero-shot with a reasoning instruction. Each condition used GPT-6.2 Sol with low reasoning effort, a 32,768-token completion limit, R2-r2 prompts and R2-r5 references with scorer v7. Inputs were PyMuPDF text or 150 dpi page images. One initial image request (Phillips identifiers) returned HTTP 503. Its unchanged Batch retry supplied the only retained response for that case. The original manuscript snapshot is unchanged.

## Four newly completed themes

| Mode | Prompt | Valid | Defined | Content F1 (%) | Fact F1 (%) | Pooled fact F1 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Text | ZS | 40/40 | 40 | 72.38 | 72.33 | 66.67 |
| Text | SS | 40/40 | 40 | 73.79 | 73.80 | 68.29 |
| Text | CoT | 40/40 | 40 | 77.09 | 76.85 | 71.45 |
| Images | ZS | 40/40 | 40 | 75.19 | 74.93 | 68.33 |
| Images | SS | 39/40 | 40 | 76.11 | 76.02 | 70.28 |
| Images | CoT | 40/40 | 40 | 74.94 | 74.72 | 69.26 |

Paired fact F1 changes in percentage points. Wins, ties and losses refer to CoT.

| Mode | Contrast | Pairs | Mean change | 95% interval | W / T / L |
| --- | --- | --- | --- | --- | --- |
| Text | CoT-ZS | 40 | +4.52 | [+1.00, +9.17] | 14 / 21 / 5 |
| Text | CoT-SS | 40 | +3.04 | [-0.01, +7.28] | 13 / 20 / 7 |
| Images | CoT-ZS | 40 | -0.21 | [-1.52, +1.07] | 7 / 27 / 6 |
| Images | CoT-SS | 40 | -1.30 | [-3.34, +0.33] | 5 / 21 / 14 |

Mean fact F1 by SDS (%). Each document contributes its defined themes.

| SDS | Text ZS | Text SS | Text CoT | Images ZS | Images SS | Images CoT |
| --- | --- | --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 62.43 | 65.24 | 84.71 | 66.00 | 65.72 | 64.92 |
| SDS_CarbonDioxide_EN_Linde | 68.80 | 69.10 | 70.56 | 67.79 | 67.83 | 70.02 |
| SDS_Chlorine_EN_Hach | 74.49 | 73.20 | 74.73 | 74.73 | 76.19 | 74.52 |
| SDS_EthanolBio_EN_Roche | 97.07 | 97.07 | 97.07 | 97.07 | 97.07 | 93.50 |
| SDS_Gasoline_EN_Phillips | 56.79 | 63.01 | 62.57 | 57.29 | 62.76 | 60.84 |
| SDS_Loctite406_DE_Henkel | 73.26 | 74.94 | 76.16 | 74.24 | 73.00 | 74.43 |
| SDS_Piryt_EN_AkzoNobel | 66.69 | 68.34 | 77.03 | 73.04 | 73.04 | 73.40 |
| SDS_SULFURIC_EN_Univar | 66.18 | 67.65 | 65.07 | 72.43 | 77.68 | 68.86 |
| SDS_Sodium_EN_Ricca | 86.75 | 85.42 | 86.51 | 88.75 | 89.35 | 88.75 |
| SDS_ecovio_PS1606_DE_BASF | 70.78 | 74.06 | 74.06 | 78.00 | 77.58 | 78.00 |

## All eleven themes

| Mode | Prompt | Valid | Defined | Content F1 (%) | Fact F1 (%) | Pooled fact F1 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Text | ZS | 110/110 | 104 | 73.20 | 86.19 | 83.45 |
| Text | SS | 110/110 | 104 | 74.31 | 86.14 | 84.13 |
| Text | CoT | 110/110 | 104 | 75.29 | 87.85 | 85.66 |
| Images | ZS | 110/110 | 104 | 75.46 | 87.50 | 84.67 |
| Images | SS | 109/110 | 104 | 74.97 | 86.70 | 84.57 |
| Images | CoT | 110/110 | 104 | 74.20 | 86.76 | 84.50 |

Paired fact F1 changes in percentage points. Wins, ties and losses refer to CoT.

| Mode | Contrast | Pairs | Mean change | 95% interval | W / T / L |
| --- | --- | --- | --- | --- | --- |
| Text | CoT-ZS | 104 | +1.66 | [+0.11, +3.34] | 19 / 75 / 10 |
| Text | CoT-SS | 104 | +1.71 | [+0.61, +3.00] | 18 / 73 / 13 |
| Images | CoT-ZS | 104 | -0.74 | [-3.31, +1.00] | 13 / 78 / 13 |
| Images | CoT-SS | 104 | +0.06 | [-0.74, +0.97] | 13 / 69 / 22 |

Mean fact F1 by SDS (%). Each document contributes its defined themes.

| SDS | Text ZS | Text SS | Text CoT | Images ZS | Images SS | Images CoT |
| --- | --- | --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 85.52 | 86.54 | 92.61 | 87.39 | 86.89 | 86.59 |
| SDS_CarbonDioxide_EN_Linde | 88.43 | 88.54 | 89.29 | 87.00 | 86.79 | 87.81 |
| SDS_Chlorine_EN_Hach | 88.24 | 88.00 | 88.08 | 88.36 | 88.95 | 88.28 |
| SDS_EthanolBio_EN_Roche | 92.99 | 90.99 | 90.99 | 92.99 | 83.49 | 81.57 |
| SDS_Gasoline_EN_Phillips | 78.44 | 82.74 | 82.63 | 79.99 | 82.17 | 82.16 |
| SDS_Loctite406_DE_Henkel | 84.52 | 85.13 | 85.57 | 86.65 | 84.69 | 86.33 |
| SDS_Piryt_EN_AkzoNobel | 83.04 | 83.82 | 87.06 | 86.31 | 86.55 | 85.65 |
| SDS_SULFURIC_EN_Univar | 85.09 | 82.95 | 84.19 | 88.15 | 87.70 | 86.72 |
| SDS_Sodium_EN_Ricca | 91.28 | 87.41 | 91.18 | 91.19 | 93.43 | 92.73 |
| SDS_ecovio_PS1606_DE_BASF | 84.54 | 85.24 | 86.64 | 87.16 | 86.52 | 89.47 |

## Interpretation and limitations

With text, CoT changed mean fact F1 by +1.66 percentage points relative to ZS. The pointwise interval excludes zero.

With images, CoT changed mean fact F1 by -0.74 percentage points relative to ZS. The pointwise interval includes zero.

### Sensitivity to individual documents

For text, the largest absolute change occurred on SDS_Acetone_DE-EN_Roth_T906, World_GHS_Classification. Fact F1 changed from 7.14% to 90.91%. Excluding this entire SDS leaves a mean CoT minus ZS difference of +1.02 points.

For images, the largest absolute change occurred on SDS_EthanolBio_EN_Roche, World_Personal_Protection_Measures. Fact F1 changed from 100.00% to 0.00%. Excluding this entire SDS leaves a mean CoT minus ZS difference of +0.40 points.

Mean paired changes across the remaining nine SDSs (percentage points). These post hoc checks retain the full sample for the primary estimates.

| Omitted SDS | Text | Images |
| --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | +1.02 | -0.73 |
| SDS_CarbonDioxide_EN_Linde | +1.76 | -0.92 |
| SDS_Chlorine_EN_Hach | +1.86 | -0.81 |
| SDS_EthanolBio_EN_Roche | +2.05 | +0.40 |
| SDS_Gasoline_EN_Phillips | +1.39 | -1.05 |
| SDS_Loctite406_DE_Henkel | +1.73 | -0.79 |
| SDS_Piryt_EN_AkzoNobel | +1.41 | -0.75 |
| SDS_SULFURIC_EN_Univar | +1.93 | -0.66 |
| SDS_Sodium_EN_Ricca | +1.85 | -0.98 |
| SDS_ecovio_PS1606_DE_BASF | +1.61 | -1.10 |

Each defined case contributes equally to mean F1. Pooled F1 combines counts. The paired bootstrap resamples ten whole SDSs with replacement 20,000 times (NumPy default generator, seed 20261213). The intervals describe document sensitivity for this sample. The study has one response per condition, ten selected documents, no independent annotation audit and no multiple-comparison adjustment. The new and historical responses were collected at different times.

[Case ledger](cases.csv) · [Summary](summary.csv) · [Paired contrasts](contrasts.csv) · [Per-theme scores](by_theme.csv) · [Per-document scores](by_doc.csv) · [Evidence hashes](sources.json)
