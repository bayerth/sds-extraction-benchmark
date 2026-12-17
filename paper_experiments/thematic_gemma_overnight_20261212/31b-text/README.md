# Gemma 4 31B PyMuPDF overnight comparison

220 responses in 110 matched SDS--theme pairs on ten Paper SDSs. 220 responses were newly generated and 0 matched responses were reused. Generation used Low reasoning and the frozen thematic R2-r2 prompts. Pair scoring used R2-r5 references and scorer v7. 104 pairs had defined fact F1 in both arms. F1 is undefined for empty predictions and references.

The section-based Gemma 4 31B launcher held its lock at the start of 70 and at the end of 69 of the 220 new requests. The recorded latency describes the observed load. Reused responses have no matching lock observation.

Parse failures were 0 for Zero-shot and 0 for Single-shot. Input-token totals were 1,321,957 and 1,380,977.

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| All pairs | 66.81 → 69.44 | 78.25 → 81.55 | +2.15 | 36/43/25 | 110 → 110 |

### By theme

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| DE_TRGS_510_Storage_class | 100.00 → 100.00 | 100.00 → 100.00 | +0.00 | 0/4/0 | 10 → 10 |
| Identifiers | 76.11 → 76.11 | 76.11 → 76.11 | -0.06 | 3/5/2 | 10 → 10 |
| Physical_Chemical_Properties | 75.31 → 77.86 | 75.26 → 77.76 | +3.11 | 5/2/3 | 10 → 10 |
| Safety_Related_Properties | 77.65 → 85.60 | 77.52 → 85.71 | +10.66 | 4/4/2 | 10 → 10 |
| World_Accidental_Release_Measures | 54.40 → 54.70 | 83.45 → 86.92 | +0.14 | 3/5/2 | 10 → 10 |
| World_Firefighting_Measures | 65.38 → 57.14 | 77.78 → 84.35 | +5.85 | 6/2/2 | 10 → 10 |
| World_First_Aid_Measures | 59.51 → 59.62 | 89.49 → 93.53 | +5.03 | 3/6/1 | 10 → 10 |
| World_GHS_Classification | 80.19 → 86.11 | 80.56 → 85.97 | +2.72 | 6/2/2 | 10 → 10 |
| World_GHS_Labeling | 81.23 → 80.13 | 88.05 → 86.53 | -4.45 | 0/7/3 | 10 → 10 |
| World_Handling_and_Storage | 39.36 → 19.15 | 79.10 → 53.03 | -31.46 | 1/1/8 | 10 → 10 |
| World_Personal_Protection_Measures | 34.04 → 62.81 | 50.67 → 92.26 | +30.81 | 5/5/0 | 10 → 10 |

### By SDS

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| SDS_Acetone_DE-EN_Roth_T906 | 72.65 → 65.59 | 75.62 → 75.62 | -3.30 | 2/5/4 | 11 → 11 |
| SDS_CarbonDioxide_EN_Linde | 49.35 → 61.47 | 73.62 → 90.34 | +14.78 | 7/4/0 | 11 → 11 |
| SDS_Chlorine_EN_Hach | 73.53 → 81.69 | 77.33 → 84.62 | +3.10 | 3/6/1 | 11 → 11 |
| SDS_EthanolBio_EN_Roche | 88.31 → 86.64 | 95.33 → 91.93 | -7.71 | 1/6/3 | 11 → 11 |
| SDS_Gasoline_EN_Phillips | 61.46 → 70.21 | 67.15 → 74.71 | +6.94 | 6/1/3 | 11 → 11 |
| SDS_Loctite406_DE_Henkel | 54.55 → 61.34 | 67.79 → 80.55 | +6.17 | 2/7/2 | 11 → 11 |
| SDS_Piryt_EN_AkzoNobel | 69.78 → 68.51 | 89.47 → 82.53 | -2.42 | 4/3/3 | 11 → 11 |
| SDS_SULFURIC_EN_Univar | 57.14 → 60.51 | 85.37 → 90.16 | +4.12 | 6/3/1 | 11 → 11 |
| SDS_Sodium_EN_Ricca | 57.39 → 72.22 | 62.77 → 75.56 | +10.47 | 4/3/3 | 11 → 11 |
| SDS_ecovio_PS1606_DE_BASF | 76.92 → 60.42 | 83.40 → 69.46 | -10.50 | 1/5/5 | 11 → 11 |
