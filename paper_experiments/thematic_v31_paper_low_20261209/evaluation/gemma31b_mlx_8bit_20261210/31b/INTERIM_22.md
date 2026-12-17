# Interim 31B configuration comparison, 10 December 2026, 20:44 CET

Thematic-v3.1 PyMuPDF text ZS only. Matched by document, schema, mode, strategy, repetition and scoring policy; input lengths and prompt fingerprints also match. Each case is weighted equally. Values show 4-bit GGUF → 8-bit MLX.

| Group | Cases | Field F1 (%) | Fact F1 (%) | Mean time (s) | 8-bit field wins/ties/losses |
|---|---:|---:|---:|---:|---:|
| All | 22 | 69.51 → 72.18 | 68.94 → 71.02 | 192.56 → 275.25 | 4/12/6 |
| First snapshot | 12 | 75.79 → 73.46 | 71.92 → 69.30 | 179.52 → 230.02 | 2/6/4 |
| New cases | 10 | 61.97 → 70.65 | 65.36 → 73.10 | 208.21 → 329.53 | 2/6/2 |
| Identifiers | 5 | 67.51 → 60.25 | 61.07 → 51.62 | 135.54 → 184.87 | 1/2/2 |
| Physical_Chemical_Properties | 6 | 69.93 → 79.09 | 69.61 → 78.77 | 246.89 → 359.25 | 1/2/3 |
| Safety_Related_Properties | 5 | 81.59 → 89.62 | 80.33 → 87.95 | 216.48 → 335.20 | 2/2/1 |
| World_GHS_Classification | 6 | 60.68 → 60.68 | 65.34 → 65.34 | 165.81 → 216.61 | 0/6/0 |
| SDS_Acetone_DE-EN_Roth_T906 | 4 | 82.14 → 75.25 | 81.02 → 73.15 | 199.37 → 256.41 | 1/1/2 |
| SDS_CarbonDioxide_EN_Linde | 4 | 74.57 → 77.16 | 72.28 → 76.19 | 173.10 → 277.15 | 1/2/1 |
| SDS_Chlorine_EN_Hach | 4 | 70.65 → 67.97 | 62.47 → 58.55 | 166.08 → 156.51 | 0/3/1 |
| SDS_EthanolBio_EN_Roche | 4 | 45.60 → 59.80 | 61.21 → 72.60 | 206.79 → 303.89 | 1/2/1 |
| SDS_Gasoline_EN_Phillips | 4 | 68.46 → 76.79 | 63.30 → 72.37 | 219.00 → 360.53 | 1/3/0 |
| SDS_Loctite406_DE_Henkel | 2 | 81.73 → 80.04 | 77.78 → 75.56 | 189.46 → 318.81 | 0/1/1 |

Sources: [31b 20261210T103624.673869Z](../../zs_zscot/31b/reports/20261210T103624.673869Z/runs.csv), [31b 20261210T194433.660291Z](reports/20261210T194433.660291Z/runs.csv), [ethanolbio 20261210T104212.005559Z](../../gemma31b_recovery/31b/ethanolbio/reports/20261210T104212.005559Z/runs.csv).
