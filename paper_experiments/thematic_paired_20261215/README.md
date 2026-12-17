# Paired thematic SDS results, 15 December 2026

Gemini 4 Carbon led on five of six mean fact F1 comparisons. GPT-6.2 Sol led on text single-shot. All ten text single-shot intervals for pairs among the five highest overall systems included zero. This does not establish equivalence. The highest single mean was 90.85% with Carbon and zero-shot page images.

The table labels refer to tested systems. Qwen4 35B A3B ran via OpenRouter on Darkbloom INT4 or locally with Q4_K_S and assistant prefill. Both disabled internal reasoning. The two GGUF Gemma 4 models, Carbon and Sol requested Low. CoT is the additional prompt instruction. Serving, reasoning, sampling and quantization differ across systems.

The main comparison includes 3,960 responses, one per system, SDS, theme, input and prompt. Matched R2-r2 system prompt hashes and R2-r5/v7 reference fact counts agree across all six systems. All 110 responses contribute to schema validity per condition. For F1, six empty German storage-class cases leave 104 matched pairs. Mean F1 weights each defined case equally. Pooled F1 uses summed counts. The separate MLX comparison adds 440 responses.

## Mean fact F1 (%)

| System | Text ZS | Text SS | Text CoT | Images ZS | Images SS | Images CoT | All | Content F1 | Pooled fact F1 | Valid / 660 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Carbon | 89.44 | 85.77 | 90.14 | 90.85 | 88.48 | 90.14 | 89.14 | 78.24 | 88.30 | 660 |
| Sol | 86.19 | 86.14 | 87.85 | 87.50 | 86.70 | 86.76 | 86.86 | 74.57 | 84.49 | 659 |
| 31B | 80.98 | 83.13 | 81.34 | 83.06 | 82.16 | 82.76 | 82.24 | 70.72 | 80.45 | 658 |
| Qwen4 API | 78.36 | 83.55 | 77.61 | 80.04 | 80.28 | 78.95 | 79.80 | 67.83 | 77.63 | 641 |
| Qwen4 local | 72.69 | 81.02 | 76.41 | 78.04 | 82.03 | 78.28 | 78.08 | 64.78 | 74.40 | 621 |
| E4B | 62.28 | 65.76 | 59.77 | 61.02 | 60.72 | 58.96 | 61.42 | 49.90 | 57.07 | 305 |

## Paired differences in percentage points

Each entry is the first condition minus the second with the pointwise 95% document bootstrap interval. Bold intervals exclude zero. NumPy default_rng(20261213) drew 20,000 samples of ten SDSs with replacement using multinomial counts. Every selected SDS contributes all its pairs with multiplicity. Intervals describe sensitivity to the observed mix of ten selected documents. They omit generation variation, annotation uncertainty and multiplicity adjustment. Interpret all contrasts as exploratory. Each individual condition includes 104 F1 pairs. An aggregate across three or six conditions has 312 or 624 pairs, still in ten clusters.

### All prompts

| System A minus B | All six | Text | Images |
| --- | ---: | ---: | ---: |
| Carbon − Sol | **+2.28 [+0.40, +4.22]** | **+1.72 [+0.15, +3.47]** | **+2.83 [+0.44, +5.38]** |
| Carbon − 31B | **+6.90 [+4.34, +9.45]** | **+6.63 [+3.76, +9.44]** | **+7.16 [+4.68, +9.73]** |
| Carbon − Qwen4 API | **+9.34 [+5.33, +14.30]** | **+8.61 [+4.01, +14.07]** | **+10.07 [+4.45, +16.52]** |
| Carbon − Qwen4 local | **+11.06 [+7.40, +14.58]** | **+11.75 [+6.90, +16.76]** | **+10.37 [+7.29, +13.36]** |
| Carbon − E4B | **+27.72 [+23.06, +32.68]** | **+25.85 [+19.74, +32.49]** | **+29.59 [+25.59, +33.52]** |
| Sol − 31B | **+4.62 [+2.28, +7.51]** | **+4.91 [+2.05, +7.87]** | **+4.33 [+2.06, +7.42]** |
| Sol − Qwen4 API | **+7.06 [+3.74, +11.02]** | **+6.89 [+2.46, +12.31]** | **+7.23 [+3.11, +12.28]** |
| Sol − Qwen4 local | **+8.78 [+5.13, +12.15]** | **+10.02 [+5.05, +15.24]** | **+7.54 [+4.26, +10.59]** |
| Sol − E4B | **+25.44 [+21.30, +29.73]** | **+24.13 [+18.38, +30.31]** | **+26.76 [+22.87, +30.25]** |
| 31B − Qwen4 API | +2.44 [-0.74, +6.22] | +1.98 [-1.49, +6.38] | +2.90 [-3.02, +8.68] |
| 31B − Qwen4 local | **+4.16 [+1.94, +6.20]** | **+5.11 [+2.07, +8.24]** | **+3.21 [+0.06, +6.12]** |
| 31B − E4B | **+20.82 [+17.14, +24.82]** | **+19.21 [+14.55, +24.63]** | **+22.43 [+18.26, +26.30]** |
| Qwen4 API − Qwen4 local | +1.72 [-2.58, +5.58] | +3.13 [-0.02, +5.86] | +0.31 [-6.44, +6.02] |
| Qwen4 API − E4B | **+18.38 [+13.29, +23.14]** | **+17.24 [+14.26, +21.61]** | **+19.52 [+11.32, +25.85]** |
| Qwen4 local − E4B | **+16.66 [+13.12, +20.71]** | **+14.10 [+9.94, +19.04]** | **+19.22 [+15.84, +22.72]** |

### Text

| System A minus B | Text ZS | Text SS | Text CoT |
| --- | ---: | ---: | ---: |
| Carbon − Sol | **+3.25 [+1.08, +5.64]** | -0.37 [-3.04, +2.16] | **+2.29 [+0.89, +3.83]** |
| Carbon − 31B | **+8.45 [+3.66, +13.15]** | +2.64 [-0.70, +5.98] | **+8.81 [+5.65, +11.59]** |
| Carbon − Qwen4 API | **+11.08 [+5.39, +17.44]** | +2.22 [-0.95, +6.23] | **+12.53 [+6.88, +18.94]** |
| Carbon − Qwen4 local | **+16.75 [+10.91, +22.86]** | +4.76 [-0.93, +11.51] | **+13.73 [+8.41, +20.21]** |
| Carbon − E4B | **+27.16 [+21.36, +33.25]** | **+20.01 [+13.64, +27.24]** | **+30.37 [+22.65, +38.39]** |
| Sol − 31B | **+5.21 [+1.00, +10.07]** | +3.01 [-0.25, +6.03] | **+6.52 [+2.93, +9.69]** |
| Sol − Qwen4 API | **+7.83 [+2.33, +14.74]** | +2.60 [-0.97, +6.77] | **+10.24 [+4.93, +16.07]** |
| Sol − Qwen4 local | **+13.50 [+8.19, +18.75]** | +5.13 [-0.45, +11.70] | **+11.44 [+6.09, +17.75]** |
| Sol − E4B | **+23.91 [+18.55, +29.63]** | **+20.38 [+14.20, +27.22]** | **+28.08 [+20.67, +35.68]** |
| 31B − Qwen4 API | +2.62 [-2.62, +9.29] | -0.42 [-2.73, +2.03] | +3.72 [-1.10, +9.16] |
| 31B − Qwen4 local | **+8.29 [+4.12, +12.19]** | +2.12 [-1.93, +6.77] | **+4.93 [+0.21, +10.45]** |
| 31B − E4B | **+18.71 [+12.88, +25.06]** | **+17.37 [+11.26, +23.44]** | **+21.56 [+15.36, +28.29]** |
| Qwen4 API − Qwen4 local | +5.67 [-0.18, +10.97] | +2.53 [-0.76, +5.82] | +1.20 [-4.34, +5.92] |
| Qwen4 API − E4B | **+16.08 [+12.33, +19.94]** | **+17.79 [+12.76, +23.14]** | **+17.84 [+12.69, +24.10]** |
| Qwen4 local − E4B | **+10.41 [+4.70, +16.94]** | **+15.26 [+11.36, +19.19]** | **+16.64 [+10.12, +23.64]** |

### Page images

| System A minus B | Images ZS | Images SS | Images CoT |
| --- | ---: | ---: | ---: |
| Carbon − Sol | **+3.35 [+1.60, +5.27]** | +1.78 [-2.81, +5.83] | **+3.38 [+0.95, +6.26]** |
| Carbon − 31B | **+7.79 [+4.99, +10.94]** | **+6.32 [+3.65, +9.05]** | **+7.39 [+4.13, +10.86]** |
| Carbon − Qwen4 API | **+10.81 [+5.95, +16.58]** | **+8.20 [+0.76, +15.96]** | **+11.19 [+6.03, +17.30]** |
| Carbon − Qwen4 local | **+12.80 [+9.53, +16.30]** | **+6.45 [+2.13, +10.51]** | **+11.86 [+8.82, +15.10]** |
| Carbon − E4B | **+29.83 [+26.25, +33.30]** | **+27.76 [+21.51, +34.00]** | **+31.18 [+27.85, +34.89]** |
| Sol − 31B | **+4.44 [+1.75, +7.37]** | **+4.54 [+1.30, +8.53]** | **+4.01 [+0.74, +7.73]** |
| Sol − Qwen4 API | **+7.46 [+3.00, +12.64]** | **+6.42 [+1.89, +12.35]** | **+7.81 [+3.86, +12.40]** |
| Sol − Qwen4 local | **+9.46 [+5.89, +13.30]** | **+4.67 [+1.47, +7.61]** | **+8.49 [+3.86, +12.84]** |
| Sol − E4B | **+26.48 [+22.69, +30.18]** | **+25.98 [+19.98, +31.80]** | **+27.81 [+24.18, +31.39]** |
| 31B − Qwen4 API | +3.02 [-2.65, +8.61] | +1.88 [-4.20, +7.69] | +3.81 [-2.66, +10.23] |
| 31B − Qwen4 local | **+5.02 [+0.67, +9.09]** | +0.13 [-3.22, +3.18] | **+4.48 [+0.74, +7.94]** |
| 31B − E4B | **+22.04 [+17.75, +26.30]** | **+21.44 [+14.42, +27.87]** | **+23.80 [+20.38, +26.79]** |
| Qwen4 API − Qwen4 local | +2.00 [-5.34, +8.23] | -1.75 [-7.92, +3.79] | +0.67 [-6.50, +6.81] |
| Qwen4 API − E4B | **+19.02 [+11.95, +24.23]** | **+19.56 [+8.41, +28.82]** | **+19.99 [+13.03, +26.01]** |
| Qwen4 local − E4B | **+17.03 [+13.56, +20.77]** | **+21.31 [+15.59, +26.62]** | **+19.32 [+15.66, +23.54]** |

### Prompt effects on text

| System | SS − ZS | CoT − ZS | CoT − SS |
| --- | ---: | ---: | ---: |
| Carbon | **-3.66 [-6.71, -1.15]** | +0.70 [-0.44, +1.88] | **+4.37 [+1.91, +7.37]** |
| Sol | -0.05 [-1.31, +1.21] | **+1.66 [+0.11, +3.34]** | **+1.71 [+0.61, +3.00]** |
| 31B | +2.15 [-2.64, +6.97] | +0.35 [-1.96, +3.29] | -1.80 [-5.86, +1.91] |
| Qwen4 API | **+5.19 [+1.65, +8.84]** | -0.75 [-3.22, +1.79] | **-5.94 [-9.28, -2.70]** |
| Qwen4 local | **+8.33 [+2.96, +13.31]** | +3.72 [-0.51, +8.21] | -4.61 [-9.05, +1.25] |
| E4B | +3.48 [-0.66, +8.17] | -2.50 [-5.74, +1.12] | **-5.99 [-12.23, -0.48]** |

### Prompt effects on images

| System | SS − ZS | CoT − ZS | CoT − SS |
| --- | ---: | ---: | ---: |
| Carbon | -2.37 [-5.97, +0.18] | -0.70 [-1.74, +0.25] | +1.66 [-1.27, +5.32] |
| Sol | -0.80 [-2.92, +0.71] | -0.74 [-3.31, +1.00] | +0.06 [-0.74, +0.97] |
| 31B | -0.90 [-3.44, +1.21] | -0.30 [-2.57, +1.80] | +0.60 [-2.61, +3.93] |
| Qwen4 API | +0.24 [-1.84, +2.13] | -1.09 [-2.68, +0.25] | -1.33 [-4.04, +0.81] |
| Qwen4 local | +3.98 [-0.69, +8.30] | +0.23 [-1.20, +1.68] | -3.75 [-7.34, +0.12] |
| E4B | -0.30 [-5.41, +4.19] | -2.06 [-5.45, +1.40] | -1.76 [-5.42, +2.04] |

### Page images minus text

| System | ZS | SS | CoT | All prompts |
| --- | ---: | ---: | ---: | ---: |
| Carbon | **+1.41 [+0.16, +2.79]** | **+2.70 [+1.55, +3.94]** | +0.00 [-0.93, +0.83] | **+1.37 [+0.79, +2.00]** |
| Sol | **+1.31 [+0.34, +2.20]** | +0.55 [-1.67, +2.58] | -1.09 [-3.55, +0.93] | +0.26 [-1.37, +1.63] |
| 31B | +2.08 [-1.84, +5.95] | -0.97 [-3.85, +1.99] | +1.42 [-1.06, +4.00] | +0.84 [-0.56, +2.26] |
| Qwen4 API | +1.68 [-5.51, +9.09] | -3.27 [-9.66, +3.22] | +1.34 [-5.51, +8.48] | -0.08 [-6.61, +6.62] |
| Qwen4 local | +5.35 [-0.32, +11.44] | +1.01 [-2.86, +5.36] | +1.87 [-1.85, +7.62] | +2.74 [-1.09, +7.29] |
| E4B | -1.26 [-7.53, +4.76] | -5.04 [-11.06, +1.18] | -0.82 [-6.65, +4.82] | -2.37 [-7.21, +2.35] |

### Prompt change on text minus the same change on images

| System | SS − ZS | CoT − ZS | CoT − SS |
| --- | ---: | ---: | ---: |
| Carbon | -1.30 [-3.45, +0.73] | +1.41 [-0.13, +2.96] | **+2.70 [+1.33, +4.06]** |
| Sol | +0.76 [-1.22, +2.73] | **+2.40 [+0.38, +4.72]** | **+1.64 [+0.12, +3.27]** |
| 31B | +3.05 [-2.91, +8.89] | +0.65 [-2.65, +4.72] | -2.40 [-7.37, +2.46] |
| Qwen4 API | **+4.95 [+1.30, +9.04]** | +0.34 [-2.81, +3.17] | **-4.61 [-7.74, -1.60]** |
| Qwen4 local | +4.35 [-0.79, +10.11] | +3.49 [-1.13, +8.71] | -0.86 [-5.39, +3.32] |
| E4B | +3.78 [-2.98, +11.69] | -0.44 [-4.19, +3.15] | -4.23 [-11.59, +2.14] |

## Previously discussed contrasts and sensitivity checks

| Finding | Observed result |
| --- | ---: |
| Sol minus E4B | Panel A (ZS and SS) **+24.19 [+19.89, +28.51]**. All six conditions **+25.44 [+21.30, +29.73]**. |
| E4B schema validity, SS minus ZS | Text +30.00 pp [15.45, 42.73]. Images +35.45 pp [25.45, 45.45]. Both fact F1 intervals include zero. |
| Sol on the four newly completed themes | CoT minus ZS was +4.52 pp [1.00, 9.17] for text and −0.21 pp [−1.52, 1.07] for images. |
| Sol text CoT minus ZS | Roth GHS improved from 7.14% to 90.91%. Excluding Roth leaves +1.02 pp overall. |
| Sol image CoT minus ZS | Roche personal protection fell from 100% to 0%. Excluding Roche changes the mean difference to +0.40 pp. |
| 31B image SS minus ZS | GHS classification +20.02 pp and handling and storage −41.80 pp, with −0.90 pp across themes. |
| Qwen4 API minus local | All six condition-specific fact F1 intervals include zero. The schema rate difference is +3.03 pp [0.91, 5.61] across 660 pairs. |
| Separate MLX E4B Low minus None | Text **+8.99 [+2.46, +13.77]**. Images **+10.51 [+3.35, +18.57]**. Removing the Linde GHS image case with a varying v7 reference count leaves +10.36 pp. |

## Mean fact F1 by SDS (%)

| SDS | Defined | Carbon | Sol | 31B | Qwen4 API | Qwen4 local | E4B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SDS_Acetone_DE-EN_Roth_T906 | 66 | 90.06 | 87.59 | 81.25 | 73.23 | 81.29 | 71.35 |
| SDS_CarbonDioxide_EN_Linde | 66 | 89.08 | 87.98 | 85.36 | 85.35 | 82.67 | 65.29 |
| SDS_Chlorine_EN_Hach | 60 | 90.30 | 88.32 | 83.95 | 85.45 | 76.41 | 66.00 |
| SDS_EthanolBio_EN_Roche | 60 | 95.45 | 88.84 | 84.80 | 68.31 | 78.82 | 56.81 |
| SDS_Gasoline_EN_Phillips | 60 | 89.23 | 81.35 | 76.49 | 75.27 | 67.97 | 54.32 |
| SDS_Loctite406_DE_Henkel | 66 | 85.87 | 85.48 | 78.87 | 77.13 | 74.10 | 56.06 |
| SDS_Piryt_EN_AkzoNobel | 60 | 89.76 | 85.41 | 82.93 | 82.23 | 79.33 | 48.44 |
| SDS_SULFURIC_EN_Univar | 60 | 88.79 | 85.80 | 87.41 | 86.16 | 90.28 | 69.17 |
| SDS_Sodium_EN_Ricca | 60 | 87.98 | 91.21 | 75.56 | 82.22 | 72.33 | 58.00 |
| SDS_ecovio_PS1606_DE_BASF | 66 | 85.46 | 86.59 | 85.54 | 82.69 | 77.28 | 67.30 |

## Mean fact F1 by Theme (%)

| Theme | Defined | Carbon | Sol | 31B | Qwen4 API | Qwen4 local | E4B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DE_TRGS_510_Storage_class | 24 | 100.00 | 100.00 | 100.00 | 98.61 | 100.00 | 81.65 |
| Identifiers | 60 | 83.00 | 84.55 | 83.72 | 83.01 | 91.97 | 70.20 |
| Physical_Chemical_Properties | 60 | 68.96 | 66.11 | 73.82 | 63.84 | 62.06 | 47.00 |
| Safety_Related_Properties | 60 | 76.73 | 66.49 | 78.38 | 65.65 | 59.91 | 22.85 |
| World_Accidental_Release_Measures | 60 | 99.17 | 92.58 | 84.24 | 84.62 | 82.93 | 74.08 |
| World_Firefighting_Measures | 60 | 88.18 | 88.70 | 78.40 | 79.00 | 73.53 | 64.80 |
| World_First_Aid_Measures | 60 | 100.00 | 96.77 | 93.73 | 91.20 | 91.90 | 83.24 |
| World_GHS_Classification | 60 | 85.62 | 81.95 | 82.33 | 81.36 | 77.94 | 52.67 |
| World_GHS_Labeling | 60 | 97.36 | 93.70 | 84.50 | 82.18 | 71.15 | 63.57 |
| World_Handling_and_Storage | 60 | 91.34 | 97.35 | 79.58 | 74.96 | 77.03 | 58.37 |
| World_Personal_Protection_Measures | 60 | 96.67 | 95.12 | 76.59 | 84.64 | 83.58 | 69.29 |

## Evidence and reproduction

Run `analyze.py` followed by `report.py` in this directory with Python and NumPy. Both are offline. Each row in [cases](cases.csv) contains a response or receipt path and SHA-256. [Source ledgers](sources.json) identify the archived inputs. E4B combines the matched manuscript records with the two completed 40-row CoT reports. The analysis uses the [31B](../thematic_matrix_r4_20261213/gemma31b-results/README.md), [Carbon](../thematic_matrix_r4_20261213/carbon-results/README.md), [Sol](../thematic_matrix_r4_20261213/sol-results/README.md), [final Qwen4](../thematic_matrix_r4_20261213/qwen4-results-660/README.md) and [separate MLX](../thematic_e4b_mlx_reasoning_20261215/results/README.md) records. One Qwen4 local parse failure remains in the study. Superseded API attempts do not contribute additional observations. No v8 rescoring.

[Workbook](../../outputs/sds_paired_20261215/SDS-Vergleiche.xlsx) · [Conditions](summary.csv) · [All paired contrasts](contrasts.csv) · [Per-document differences and leave-one-out means](document_effects.csv) · [Per-theme differences](theme_effects.csv) · [Largest absolute changes](largest_changes.csv).

In the ledgers, scope 4 covers identifiers, GHS classification, physical and chemical properties and safety-related properties. Scope 7 covers the complementary themes. Scope 11 includes both. These are overlapping summaries. The joint input and prompt contrasts change both factors and do not isolate either. In interaction rows, a and b are the two changes in percentage points. The signs in all tables use unrounded scores.
