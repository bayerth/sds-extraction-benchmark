# Carbon results for the eleven-theme R4 matrix

14 December 2026. Gemini 4 Carbon via OpenRouter. All 380 new requests completed with HTTP 200, distinct response IDs and normal stop. All parsed and passed schema validation. Of these, 371 responses used Markdown fences and nine returned plain JSON. No repairs were needed.

## New run and cost

The 380 new responses cost USD 27.951696 (EUR 25.83 at the fixed 1.0820 rate). The inference budget was EUR 38. The summed request time was 73.9 minutes. Charges exclude the 280 earlier controls. [Run details](new380.csv).

| Input | Prompt | Calls | Input tokens | Output tokens | USD | EUR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| All | All | 380 | 5,934,459 | 210,693 | 27.95 | 25.83 |
| Text | ZS | 40 | 493,366 | 21,976 | 2.41 | 2.23 |
| Text | SS | 110 | 1,356,389 | 51,024 | 6.45 | 5.96 |
| Text | CoT | 40 | 495,006 | 21,987 | 2.42 | 2.24 |
| Images | ZS | 40 | 755,458 | 21,888 | 3.46 | 3.20 |
| Images | SS | 110 | 2,077,142 | 50,747 | 9.32 | 8.62 |
| Images | CoT | 40 | 757,098 | 43,071 | 3.89 | 3.60 |

## Matched evaluation

The new run added all 220 single-shot (SS) requests and the 160 zero-shot (ZS) and stepwise checking (CoT) requests on the four original themes. The 280 archived requests cover the other seven themes under ZS and CoT. Scoring those outputs again reproduced their original v7 counts, content and fact F1 and validity. The 380 new responses alone have a different theme mix by prompt and should not be used to compare prompt strategies.

Ten SDSs, eleven themes, full PyMuPDF text or all 150 dpi pages, one generation per condition, Low reasoning, 32,768 output limit. Generation uses R2-r2 and evaluation uses R2-r5 references with scorer v7. All 660 cases have matching prompt fingerprints and reference fact counts across Carbon and Sol. Each condition includes six correctly empty German storage-class cases with undefined F1, leaving 104 defined pairs. Schema validity includes all 110. Mean F1 weights each defined case equally. Pooled scores combine fact counts. All scores are percentages.

| Input | Prompt | Valid | Mean content | Mean fact | Pooled P | Pooled R | Pooled F1 | Sol mean fact | Carbon minus Sol (pp) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | All | 660/660 | 78.24 | 89.14 | 83.20 | 94.06 | 88.30 | 86.86 | +2.28 |
| Text | ZS | 110/110 | 78.25 | 89.44 | 83.51 | 94.83 | 88.81 | 86.19 | +3.25 |
| Text | SS | 110/110 | 75.19 | 85.77 | 80.32 | 91.42 | 85.51 | 86.14 | -0.37 |
| Text | CoT | 110/110 | 78.88 | 90.14 | 83.41 | 94.83 | 88.75 | 87.85 | +2.29 |
| Images | ZS | 110/110 | 79.57 | 90.85 | 84.31 | 95.35 | 89.49 | 87.50 | +3.35 |
| Images | SS | 110/110 | 78.06 | 88.48 | 84.21 | 93.25 | 88.50 | 86.70 | +1.78 |
| Images | CoT | 110/110 | 79.48 | 90.14 | 83.49 | 94.70 | 88.74 | 86.76 | +3.38 |

## Paired fact F1 contrasts

Pointwise 95% percentile intervals use 20,000 paired resamples of the ten documents with replacement (NumPy seed 20261213). Each draw keeps the observations of each SDS together. The final columns give the minimum and maximum after dropping one SDS. Repeated conditions increase the number of cases but leave the independent sample at ten documents.

| Fixed | Contrast | Pairs | Mean pp | 95% interval | Wins/ties/losses | Leave-one-out range |
| --- | --- | ---: | ---: | --- | --- | --- |
| all | Carbon-Sol | 624 | 2.28 | [0.40, 4.22] | 193/355/76 | 1.68 to 2.86 |
| Text | SS-ZS | 104 | -3.66 | [-6.71, -1.15] | 13/70/21 | -4.13 to -2.64 |
| Text | CoT-ZS | 104 | 0.70 | [-0.44, 1.88] | 13/83/8 | 0.31 to 1.11 |
| Text | CoT-SS | 104 | 4.37 | [1.91, 7.37] | 26/69/9 | 3.24 to 4.94 |
| Text ZS | Carbon-Sol | 104 | 3.25 | [1.08, 5.64] | 38/55/11 | 2.48 to 3.72 |
| Text SS | Carbon-Sol | 104 | -0.37 | [-3.04, 2.16] | 28/61/15 | -1.06 to 0.58 |
| Text CoT | Carbon-Sol | 104 | 2.29 | [0.89, 3.83] | 29/62/13 | 1.79 to 2.69 |
| Images | SS-ZS | 104 | -2.37 | [-5.97, 0.18] | 15/74/15 | -2.92 to -0.85 |
| Images | CoT-ZS | 104 | -0.70 | [-1.74, 0.25] | 9/86/9 | -0.95 to -0.39 |
| Images | CoT-SS | 104 | 1.66 | [-1.27, 5.32] | 17/70/17 | 0.22 to 2.42 |
| Images ZS | Carbon-Sol | 104 | 3.35 | [1.60, 5.27] | 33/61/10 | 2.64 to 3.93 |
| Images SS | Carbon-Sol | 104 | 1.78 | [-2.81, 5.83] | 30/62/12 | 0.52 to 3.59 |
| Images CoT | Carbon-Sol | 104 | 3.38 | [0.95, 6.26] | 35/54/15 | 2.26 to 4.07 |
| ZS | Images-Text | 104 | 1.41 | [0.16, 2.79] | 23/70/11 | 0.98 to 1.83 |
| SS | Images-Text | 104 | 2.70 | [1.55, 3.94] | 27/70/7 | 2.29 to 2.98 |
| CoT | Images-Text | 104 | 0.00 | [-0.93, 0.83] | 19/71/14 | -0.19 to 0.35 |

## Documents

| Doc | Defined | Carbon content | Carbon fact | Sol fact | Difference (pp) | Carbon FP | Carbon FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SDS_Acetone_DE-EN_Roth_T906 | 66 | 81.91 | 90.06 | 87.59 | 2.47 | 146 | 56 |
| SDS_CarbonDioxide_EN_Linde | 66 | 72.50 | 89.08 | 87.98 | 1.11 | 254 | 59 |
| SDS_Chlorine_EN_Hach | 60 | 86.89 | 90.30 | 88.32 | 1.98 | 171 | 51 |
| SDS_EthanolBio_EN_Roche | 60 | 85.43 | 95.45 | 88.84 | 6.61 | 109 | 7 |
| SDS_Gasoline_EN_Phillips | 60 | 80.63 | 89.23 | 81.35 | 7.88 | 215 | 61 |
| SDS_Loctite406_DE_Henkel | 66 | 65.81 | 85.87 | 85.48 | 0.38 | 263 | 103 |
| SDS_Piryt_EN_AkzoNobel | 60 | 76.55 | 89.76 | 85.41 | 4.35 | 166 | 42 |
| SDS_SULFURIC_EN_Univar | 60 | 62.33 | 88.79 | 85.80 | 2.99 | 128 | 18 |
| SDS_Sodium_EN_Ricca | 60 | 85.37 | 87.98 | 91.21 | -3.22 | 78 | 44 |
| SDS_ecovio_PS1606_DE_BASF | 66 | 85.68 | 85.46 | 86.59 | -1.14 | 210 | 103 |

## Themes

| Theme | Defined | Carbon content | Carbon fact | Sol fact | Difference (pp) | Carbon FP | Carbon FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DE_TRGS_510_Storage_class | 24 | 100.00 | 100.00 | 100.00 | 0.00 | 0 | 0 |
| Identifiers | 60 | 83.00 | 83.00 | 84.55 | -1.54 | 166 | 0 |
| Physical_Chemical_Properties | 60 | 68.33 | 68.96 | 66.11 | 2.84 | 954 | 282 |
| Safety_Related_Properties | 60 | 77.17 | 76.73 | 66.49 | 10.24 | 329 | 49 |
| World_Accidental_Release_Measures | 60 | 84.13 | 99.17 | 92.58 | 6.59 | 5 | 5 |
| World_Firefighting_Measures | 60 | 75.97 | 88.18 | 88.70 | -0.52 | 51 | 45 |
| World_First_Aid_Measures | 60 | 77.02 | 100.00 | 96.77 | 3.23 | 0 | 0 |
| World_GHS_Classification | 60 | 86.12 | 85.62 | 81.95 | 3.67 | 156 | 58 |
| World_GHS_Labeling | 60 | 91.91 | 97.36 | 93.70 | 3.66 | 3 | 33 |
| World_Handling_and_Storage | 60 | 65.68 | 91.34 | 97.35 | -6.01 | 61 | 57 |
| World_Personal_Protection_Measures | 60 | 64.36 | 96.67 | 95.12 | 1.54 | 15 | 15 |

## Interpretation and checks

The highest observed mean fact F1 was 90.85% with image ZS. CoT added little on average. For image CoT, a single Phillips safety-properties request contributed 17,369 of 21,166 reported reasoning tokens in the new run. The lower text SS mean relative to ZS warrants a closer look at how the evaluator treats context.

- Text. Handling and storage contributed -2.56 points to SS minus ZS across 104 defined pairs. Its own mean difference was -26.63 points across ten documents.
- Images. Handling and storage contributed -1.67 points to SS minus ZS across 104 defined pairs. Its own mean difference was -17.34 points across ten documents.

Across both input modes, 12 of 20 handling and storage scores declined. In seven of the twelve, the multiset of exact (field, Text item) pairs, including multiplicity, was identical. This diagnostic ignores headings and other scope metadata. It cannot establish that the outputs have equivalent meaning. On Ricca the SS answers preserved the entire passage under the same field but omitted the source heading that established the context. In both modes this changed four matches to four surplus and four missed facts. The reported scores remain unchanged. [Paired records](handling.csv).

Physicochemical properties accounted for 954 of the 1,740 surplus fact units. These include representation and scope mismatches. They cannot be interpreted as a count of invented claims.

The intervals are exploratory, with no adjustment for multiple comparisons or generation variability. Serving dates and hosted routes differ. The scoring rules were refined on the study documents. There is no independent double annotation. The manuscript snapshot remains unchanged.

## Reproduction

From the repository root run the following offline commands. The first script verifies the staged inputs, imports archived answers through the project parser, scores all Carbon cases and checks the Sol case ledger. The second writes the diagnostic and this report.

```sh
.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/analyze_carbon.py
.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/carbon_report.py
```

[Cases](cases.csv) · [Conditions and subsets](summary.csv) · [All contrasts](contrasts.csv) · [Per SDS](by_doc.csv) · [Per theme](by_theme.csv) · [Source hashes](sources.json) · [Local archive checksum](evidence.sha256). The local archive includes provider responses and supplier material. Keep it outside public releases.
