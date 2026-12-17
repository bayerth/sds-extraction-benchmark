# Gemma 4 E4B page images overnight comparison

220 responses in 110 matched SDS--theme pairs on ten Paper SDSs. 140 responses were newly generated and 80 matched responses were reused. Generation used Low reasoning and the frozen thematic R2-r2 prompts. Pair scoring used R2-r5 references and scorer v7. 104 pairs had defined fact F1 in both arms. F1 is undefined for empty predictions and references.

The section-based Gemma 4 31B launcher held its lock at the start of 140 and at the end of 140 of the 140 new requests. The recorded latency describes the observed load. Reused responses have no matching lock observation.

Parse failures were 0 for Zero-shot and 0 for Single-shot. Input-token totals were 1,765,400 and 1,824,420.

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| All pairs | 43.44 → 41.45 | 57.40 → 56.65 | -0.30 | 49/22/33 | 34 → 73 |

### By theme

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| DE_TRGS_510_Storage_class | 37.50 → 55.56 | 37.50 → 55.56 | +5.95 | 1/2/1 | 9 → 6 |
| Identifiers | 75.56 → 64.20 | 75.56 → 64.20 | -13.22 | 4/1/5 | 7 → 8 |
| Physical_Chemical_Properties | 39.73 → 40.62 | 40.35 → 41.13 | +1.42 | 6/1/3 | 0 → 3 |
| Safety_Related_Properties | 26.97 → 19.21 | 26.52 → 19.89 | -3.54 | 3/4/3 | 2 → 4 |
| World_Accidental_Release_Measures | 53.21 → 43.94 | 73.02 → 81.60 | +11.17 | 5/3/2 | 4 → 10 |
| World_Firefighting_Measures | 50.37 → 42.67 | 62.70 → 66.36 | +5.75 | 6/1/3 | 3 → 10 |
| World_First_Aid_Measures | 45.69 → 46.15 | 73.40 → 82.94 | +8.14 | 6/3/1 | 4 → 8 |
| World_GHS_Classification | 41.35 → 47.26 | 40.71 → 44.98 | +7.29 | 5/3/2 | 3 → 6 |
| World_GHS_Labeling | 46.92 → 54.41 | 61.40 → 57.62 | -1.59 | 6/1/3 | 0 → 9 |
| World_Handling_and_Storage | 37.31 → 17.73 | 55.45 → 42.49 | -9.50 | 4/0/6 | 2 → 6 |
| World_Personal_Protection_Measures | 43.06 → 45.37 | 74.47 → 66.90 | -11.40 | 3/3/4 | 0 → 3 |

### By SDS

| Group | Pooled content F1 (%) | Pooled fact F1 (%) | Mean paired fact Δ (pp) | Fact wins/ties/losses | Schema-valid |
| --- | ---: | ---: | ---: | ---: | ---: |
| SDS_Acetone_DE-EN_Roth_T906 | 64.29 → 57.02 | 69.70 → 73.19 | +5.15 | 5/3/3 | 3 → 7 |
| SDS_CarbonDioxide_EN_Linde | 42.86 → 45.45 | 58.76 → 56.36 | +4.19 | 5/3/3 | 0 → 7 |
| SDS_Chlorine_EN_Hach | 56.80 → 59.14 | 58.33 → 62.50 | +9.20 | 8/2/0 | 4 → 9 |
| SDS_EthanolBio_EN_Roche | 23.59 → 26.17 | 34.23 → 37.89 | +4.85 | 3/5/2 | 5 → 8 |
| SDS_Gasoline_EN_Phillips | 42.35 → 36.01 | 52.61 → 51.90 | -9.83 | 5/0/5 | 3 → 6 |
| SDS_Loctite406_DE_Henkel | 27.68 → 31.72 | 47.89 → 49.10 | +2.00 | 6/1/4 | 3 → 8 |
| SDS_Piryt_EN_AkzoNobel | 27.44 → 24.84 | 58.42 → 46.19 | -11.39 | 4/0/6 | 3 → 6 |
| SDS_SULFURIC_EN_Univar | 46.63 → 52.12 | 72.65 → 81.11 | +5.61 | 4/3/3 | 6 → 7 |
| SDS_Sodium_EN_Ricca | 66.67 → 58.59 | 68.49 → 62.71 | -15.24 | 4/1/5 | 4 → 6 |
| SDS_ecovio_PS1606_DE_BASF | 52.90 → 49.06 | 57.66 → 61.97 | +1.11 | 5/4/2 | 3 → 9 |
