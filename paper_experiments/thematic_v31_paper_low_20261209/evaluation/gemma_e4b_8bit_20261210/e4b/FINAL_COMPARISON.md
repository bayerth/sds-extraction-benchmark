# Completed Gemma 4 E4B comparison

Thematic-v3.1, ten SDS, one generation per condition. The 8-bit run has 160 native scored rows and zero API errors. Two Hach Safety text responses failed parsing and received zero. The 4-bit baseline is missing both Piryt Safety image responses due to HTTP 400. Each pair matches document, schema, modality, strategy, repetition, input length and prompt hash. Tables give equal weight to cases and show 4-bit GGUF Q4_K_M → 8-bit MLX.

| Input | Prompt | Schema | Pairs | Strict field F1 (%) | Anchored fact F1 (%) |
|---|---|---|---:|---:|---:|
| pymupdf | zero-shot | All | 40 | 35.84 → 42.45 | 36.50 → 43.77 |
| pymupdf | zero-shot | Identifiers | 10 | 48.44 → 54.63 | 39.75 → 43.13 |
| pymupdf | zero-shot | Physical_Chemical_Properties | 10 | 43.05 → 49.85 | 45.04 → 50.90 |
| pymupdf | zero-shot | Safety_Related_Properties | 10 | 19.62 → 23.89 | 20.07 → 24.28 |
| pymupdf | zero-shot | World_GHS_Classification | 10 | 32.27 → 41.43 | 41.14 → 56.76 |
| pymupdf | zero-shot-cot | All | 40 | 34.05 → 43.08 | 36.09 → 41.52 |
| pymupdf | zero-shot-cot | Identifiers | 10 | 49.94 → 59.57 | 42.42 → 36.74 |
| pymupdf | zero-shot-cot | Physical_Chemical_Properties | 10 | 43.65 → 50.55 | 45.19 → 51.99 |
| pymupdf | zero-shot-cot | Safety_Related_Properties | 10 | 18.98 → 21.59 | 19.14 → 22.15 |
| pymupdf | zero-shot-cot | World_GHS_Classification | 10 | 23.62 → 40.61 | 37.59 → 55.20 |
| multimodal | zero-shot | All | 39 | 33.91 → 22.97 | 35.42 → 22.43 |
| multimodal | zero-shot | Identifiers | 10 | 52.76 → 41.38 | 45.45 → 31.91 |
| multimodal | zero-shot | Physical_Chemical_Properties | 10 | 37.70 → 23.09 | 39.09 → 23.71 |
| multimodal | zero-shot | Safety_Related_Properties | 9 | 16.77 → 3.00 | 16.90 → 3.62 |
| multimodal | zero-shot | World_GHS_Classification | 10 | 26.68 → 22.42 | 38.41 → 28.61 |
| multimodal | zero-shot-cot | All | 39 | 37.39 → 24.74 | 35.28 → 24.79 |
| multimodal | zero-shot-cot | Identifiers | 10 | 53.60 → 39.10 | 47.47 → 30.87 |
| multimodal | zero-shot-cot | Physical_Chemical_Properties | 10 | 44.94 → 28.88 | 45.92 → 29.37 |
| multimodal | zero-shot-cot | Safety_Related_Properties | 9 | 14.76 → 4.79 | 14.85 → 4.74 |
| multimodal | zero-shot-cot | World_GHS_Classification | 10 | 34.01 → 24.21 | 30.83 → 32.18 |
| All | All | All | 158 | 35.29 → 33.43 | 35.83 → 33.25 |

Both arms requested Low. The LM Studio warning reported by the operator states that Low could not be mapped to custom model settings. The 8-bit run reported no positive reasoning-token counts in 160 responses; the baseline reported positive counts in 32 of 158 scored responses. Effective reasoning for MLX is unverified. Format, inference runtime and possibly reasoning differ alongside quantization. No causal bit-width comparison is possible from this run.

Native reports: [4-bit runs.csv](../../zs_zscot/e4b/reports/20261209T174001.447144Z/runs.csv), [4-bit fact_based_runs.csv](../../zs_zscot/e4b/reports/20261209T174001.447144Z/fact_based_runs.csv), [8-bit runs.csv](reports/20261210T174807.847433Z/runs.csv), [8-bit fact_based_runs.csv](reports/20261210T174807.847433Z/fact_based_runs.csv).
