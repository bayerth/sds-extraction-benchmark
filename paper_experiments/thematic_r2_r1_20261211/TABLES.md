# Thematic R2-r1 saved-response results

798 usable responses / 800 planned cells, including the 160 newly completed Sol R2 cases. Two historical E4B API failures remain excluded. Zero model calls.

All F1 columns average case F1. The inherited-GT column applies the new scorer and representation rules to the original R2 source assertions; the corrected-GT column additionally includes the three source-confirmed Roth citation/method additions. Verdict/atmosphere splits and typed field migration are symmetric contract operations in both new-policy columns. These are evaluation changes to fixed answers, not newly generated accuracy improvements.

## All available cases

| arm | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Legacy_31B | 160 | 69.10% | 78.19% | 78.08% | +8.98 | 69.59% | 77.98% |
| Legacy_Carbon | 160 | 71.76% | 79.49% | 79.60% | +7.84 | 71.92% | 79.36% |
| Legacy_E4B | 158 | 38.04% | 43.59% | 43.62% | +5.58 | 38.68% | 43.70% |
| Legacy_Sol | 160 | 69.56% | 77.54% | 77.69% | +8.13 | 69.23% | 77.04% |
| Sol_R2 | 160 | 50.85% | 67.70% | 68.00% | +17.15 | 50.80% | 67.06% |

## Common 158 cases per arm

| arm | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Legacy_31B | 158 | 69.31% | 78.52% | 78.41% | +9.10 | 69.80% | 78.30% |
| Legacy_Carbon | 158 | 71.89% | 79.72% | 79.82% | +7.94 | 72.05% | 79.58% |
| Legacy_E4B | 158 | 38.04% | 43.59% | 43.62% | +5.58 | 38.68% | 43.70% |
| Legacy_Sol | 158 | 69.58% | 77.66% | 77.81% | +8.23 | 69.25% | 77.15% |
| Sol_R2 | 158 | 50.53% | 67.50% | 67.80% | +17.27 | 50.48% | 66.85% |

## Themes

| arm | section | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Legacy_31B | Identifiers | 40 | 54.26% | 83.39% | 83.39% | +29.13 | 54.26% | 83.39% |
| Legacy_31B | Physical_Chemical_Properties | 40 | 76.31% | 77.46% | 77.29% | +0.99 | 76.89% | 77.64% |
| Legacy_31B | Safety_Related_Properties | 40 | 72.37% | 72.52% | 72.25% | -0.12 | 71.48% | 71.36% |
| Legacy_31B | World_GHS_Classification | 40 | 73.47% | 79.41% | 79.41% | +5.94 | 75.71% | 79.51% |
| Legacy_Carbon | Identifiers | 40 | 54.91% | 80.82% | 80.82% | +25.92 | 54.91% | 80.82% |
| Legacy_Carbon | Physical_Chemical_Properties | 40 | 76.25% | 74.78% | 74.98% | -1.27 | 76.94% | 75.20% |
| Legacy_Carbon | Safety_Related_Properties | 40 | 73.77% | 74.96% | 75.19% | +1.43 | 72.58% | 74.00% |
| Legacy_Carbon | World_GHS_Classification | 40 | 82.11% | 87.39% | 87.39% | +5.28 | 83.26% | 87.41% |
| Legacy_E4B | Identifiers | 40 | 48.07% | 63.05% | 63.05% | +14.98 | 47.78% | 62.76% |
| Legacy_E4B | Physical_Chemical_Properties | 40 | 47.40% | 48.41% | 48.45% | +1.05 | 48.08% | 48.86% |
| Legacy_E4B | Safety_Related_Properties | 38 | 14.62% | 14.64% | 14.76% | +0.14 | 14.83% | 14.97% |
| Legacy_E4B | World_GHS_Classification | 40 | 40.91% | 46.80% | 46.80% | +5.89 | 42.85% | 46.76% |
| Legacy_Sol | Identifiers | 40 | 57.02% | 83.54% | 83.54% | +26.52 | 57.02% | 83.54% |
| Legacy_Sol | Physical_Chemical_Properties | 40 | 73.97% | 73.78% | 73.97% | +0.00 | 74.12% | 73.71% |
| Legacy_Sol | Safety_Related_Properties | 40 | 67.98% | 68.67% | 69.08% | +1.10 | 65.74% | 66.67% |
| Legacy_Sol | World_GHS_Classification | 40 | 79.28% | 84.19% | 84.19% | +4.91 | 80.05% | 84.23% |
| Sol_R2 | Identifiers | 40 | 36.18% | 67.83% | 67.83% | +31.65 | 36.18% | 67.83% |
| Sol_R2 | Physical_Chemical_Properties | 40 | 50.01% | 67.21% | 67.42% | +17.41 | 51.22% | 67.97% |
| Sol_R2 | Safety_Related_Properties | 40 | 68.76% | 70.84% | 71.84% | +3.08 | 67.77% | 70.85% |
| Sol_R2 | World_GHS_Classification | 40 | 48.46% | 64.92% | 64.92% | +16.47 | 48.03% | 61.60% |

## Input and strategy

| arm | mode | strategy | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Legacy_31B | multimodal | zero-shot | 40 | 71.45% | 78.78% | 78.53% | +7.08 | 71.83% | 78.39% |
| Legacy_31B | multimodal | zero-shot-cot | 40 | 69.36% | 78.00% | 77.71% | +8.36 | 69.77% | 77.52% |
| Legacy_31B | pymupdf | zero-shot | 40 | 68.11% | 78.43% | 78.49% | +10.38 | 68.77% | 78.44% |
| Legacy_31B | pymupdf | zero-shot-cot | 40 | 67.48% | 77.57% | 77.60% | +10.12 | 67.98% | 77.55% |
| Legacy_Carbon | multimodal | zero-shot | 40 | 73.01% | 80.23% | 80.33% | +7.32 | 73.14% | 80.11% |
| Legacy_Carbon | multimodal | zero-shot-cot | 40 | 70.08% | 78.41% | 78.53% | +8.45 | 70.52% | 78.27% |
| Legacy_Carbon | pymupdf | zero-shot | 40 | 72.51% | 80.24% | 80.36% | +7.85 | 72.60% | 80.27% |
| Legacy_Carbon | pymupdf | zero-shot-cot | 40 | 71.44% | 79.07% | 79.17% | +7.73 | 71.42% | 78.79% |
| Legacy_E4B | multimodal | zero-shot | 39 | 38.27% | 43.92% | 43.96% | +5.68 | 38.93% | 43.81% |
| Legacy_E4B | multimodal | zero-shot-cot | 39 | 36.69% | 40.84% | 40.78% | +4.10 | 36.50% | 40.58% |
| Legacy_E4B | pymupdf | zero-shot | 40 | 39.69% | 45.45% | 45.58% | +5.89 | 40.54% | 45.75% |
| Legacy_E4B | pymupdf | zero-shot-cot | 40 | 37.49% | 44.07% | 44.11% | +6.63 | 38.71% | 44.58% |
| Legacy_Sol | multimodal | zero-shot | 40 | 68.61% | 76.74% | 76.89% | +8.28 | 68.46% | 76.46% |
| Legacy_Sol | multimodal | zero-shot-cot | 40 | 70.54% | 78.97% | 79.11% | +8.57 | 70.30% | 78.57% |
| Legacy_Sol | pymupdf | zero-shot | 40 | 68.89% | 76.25% | 76.41% | +7.52 | 68.39% | 75.59% |
| Legacy_Sol | pymupdf | zero-shot-cot | 40 | 70.21% | 78.21% | 78.37% | +8.16 | 69.78% | 77.53% |
| Sol_R2 | multimodal | zero-shot | 40 | 49.95% | 68.52% | 68.82% | +18.86 | 49.96% | 67.84% |
| Sol_R2 | multimodal | zero-shot-cot | 40 | 50.48% | 68.90% | 69.20% | +18.73 | 50.41% | 68.11% |
| Sol_R2 | pymupdf | zero-shot | 40 | 51.01% | 66.19% | 66.48% | +15.47 | 51.03% | 65.74% |
| Sol_R2 | pymupdf | zero-shot-cot | 40 | 51.96% | 67.20% | 67.51% | +15.55 | 51.80% | 66.56% |

## Documents

| arm | doc_id | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Legacy_31B | SDS_Acetone_DE-EN_Roth_T906 | 16 | 74.80% | 78.64% | 77.54% | +2.74 | 74.80% | 77.54% |
| Legacy_31B | SDS_CarbonDioxide_EN_Linde | 16 | 73.10% | 86.62% | 86.62% | +13.52 | 75.44% | 87.42% |
| Legacy_31B | SDS_Chlorine_EN_Hach | 16 | 71.00% | 81.99% | 81.99% | +10.99 | 69.83% | 80.82% |
| Legacy_31B | SDS_EthanolBio_EN_Roche | 16 | 41.38% | 49.42% | 49.42% | +8.04 | 41.36% | 49.40% |
| Legacy_31B | SDS_Gasoline_EN_Phillips | 16 | 68.56% | 84.63% | 84.63% | +16.07 | 68.72% | 84.37% |
| Legacy_31B | SDS_Loctite406_DE_Henkel | 16 | 76.89% | 86.65% | 86.65% | +9.76 | 76.78% | 86.55% |
| Legacy_31B | SDS_Piryt_EN_AkzoNobel | 16 | 64.75% | 75.01% | 75.01% | +10.26 | 64.92% | 75.17% |
| Legacy_31B | SDS_SULFURIC_EN_Univar | 16 | 78.40% | 78.40% | 78.40% | +0.00 | 78.40% | 78.40% |
| Legacy_31B | SDS_Sodium_EN_Ricca | 16 | 77.92% | 85.66% | 85.66% | +7.74 | 77.92% | 85.66% |
| Legacy_31B | SDS_ecovio_PS1606_DE_BASF | 16 | 64.20% | 74.92% | 74.92% | +10.71 | 67.70% | 74.42% |
| Legacy_Carbon | SDS_Acetone_DE-EN_Roth_T906 | 16 | 76.37% | 82.21% | 83.28% | +6.91 | 76.37% | 83.28% |
| Legacy_Carbon | SDS_CarbonDioxide_EN_Linde | 16 | 69.96% | 79.01% | 79.01% | +9.05 | 72.04% | 79.70% |
| Legacy_Carbon | SDS_Chlorine_EN_Hach | 16 | 71.64% | 81.43% | 81.43% | +9.79 | 69.19% | 78.98% |
| Legacy_Carbon | SDS_EthanolBio_EN_Roche | 16 | 45.84% | 53.01% | 53.01% | +7.17 | 45.84% | 53.01% |
| Legacy_Carbon | SDS_Gasoline_EN_Phillips | 16 | 69.08% | 82.55% | 82.55% | +13.47 | 69.46% | 82.49% |
| Legacy_Carbon | SDS_Loctite406_DE_Henkel | 16 | 84.80% | 86.23% | 86.23% | +1.43 | 84.53% | 85.99% |
| Legacy_Carbon | SDS_Piryt_EN_AkzoNobel | 16 | 57.89% | 75.78% | 75.78% | +17.89 | 57.82% | 75.71% |
| Legacy_Carbon | SDS_SULFURIC_EN_Univar | 16 | 77.43% | 77.43% | 77.43% | +0.00 | 77.43% | 77.43% |
| Legacy_Carbon | SDS_Sodium_EN_Ricca | 16 | 87.86% | 98.28% | 98.28% | +10.42 | 87.86% | 98.28% |
| Legacy_Carbon | SDS_ecovio_PS1606_DE_BASF | 16 | 76.71% | 78.97% | 78.97% | +2.26 | 78.66% | 78.71% |
| Legacy_E4B | SDS_Acetone_DE-EN_Roth_T906 | 16 | 45.97% | 52.45% | 52.84% | +6.87 | 47.57% | 54.24% |
| Legacy_E4B | SDS_CarbonDioxide_EN_Linde | 16 | 34.37% | 38.11% | 38.11% | +3.73 | 35.88% | 37.54% |
| Legacy_E4B | SDS_Chlorine_EN_Hach | 16 | 40.32% | 51.93% | 51.93% | +11.61 | 40.34% | 51.95% |
| Legacy_E4B | SDS_EthanolBio_EN_Roche | 16 | 19.77% | 29.44% | 29.44% | +9.67 | 19.77% | 29.44% |
| Legacy_E4B | SDS_Gasoline_EN_Phillips | 16 | 46.45% | 54.42% | 54.42% | +7.97 | 46.57% | 54.30% |
| Legacy_E4B | SDS_Loctite406_DE_Henkel | 16 | 35.49% | 36.51% | 36.51% | +1.02 | 35.97% | 36.93% |
| Legacy_E4B | SDS_Piryt_EN_AkzoNobel | 14 | 38.36% | 39.21% | 39.21% | +0.84 | 38.63% | 39.45% |
| Legacy_E4B | SDS_SULFURIC_EN_Univar | 16 | 52.11% | 52.11% | 52.11% | +0.00 | 51.75% | 51.75% |
| Legacy_E4B | SDS_Sodium_EN_Ricca | 16 | 42.49% | 46.84% | 46.84% | +4.35 | 42.49% | 46.84% |
| Legacy_E4B | SDS_ecovio_PS1606_DE_BASF | 16 | 25.13% | 34.29% | 34.29% | +9.17 | 27.87% | 34.01% |
| Legacy_Sol | SDS_Acetone_DE-EN_Roth_T906 | 16 | 67.56% | 76.25% | 77.76% | +10.20 | 67.53% | 77.32% |
| Legacy_Sol | SDS_CarbonDioxide_EN_Linde | 16 | 65.57% | 74.75% | 74.75% | +9.18 | 64.70% | 71.63% |
| Legacy_Sol | SDS_Chlorine_EN_Hach | 16 | 64.26% | 80.25% | 80.25% | +16.00 | 61.96% | 77.96% |
| Legacy_Sol | SDS_EthanolBio_EN_Roche | 16 | 32.90% | 40.13% | 40.13% | +7.23 | 32.86% | 40.08% |
| Legacy_Sol | SDS_Gasoline_EN_Phillips | 16 | 55.00% | 81.77% | 81.77% | +26.76 | 53.46% | 79.77% |
| Legacy_Sol | SDS_Loctite406_DE_Henkel | 16 | 81.50% | 85.98% | 85.98% | +4.48 | 80.71% | 85.27% |
| Legacy_Sol | SDS_Piryt_EN_AkzoNobel | 16 | 81.68% | 80.57% | 80.57% | -1.11 | 81.68% | 80.57% |
| Legacy_Sol | SDS_SULFURIC_EN_Univar | 16 | 74.44% | 74.44% | 74.44% | +0.00 | 74.44% | 74.44% |
| Legacy_Sol | SDS_Sodium_EN_Ricca | 16 | 89.75% | 98.08% | 98.08% | +8.33 | 90.08% | 98.41% |
| Legacy_Sol | SDS_ecovio_PS1606_DE_BASF | 16 | 82.95% | 83.20% | 83.20% | +0.25 | 84.89% | 84.93% |
| Sol_R2 | SDS_Acetone_DE-EN_Roth_T906 | 16 | 49.16% | 67.74% | 70.74% | +21.58 | 48.13% | 69.58% |
| Sol_R2 | SDS_CarbonDioxide_EN_Linde | 16 | 38.19% | 49.59% | 49.59% | +11.40 | 37.99% | 47.77% |
| Sol_R2 | SDS_Chlorine_EN_Hach | 16 | 41.79% | 67.43% | 67.43% | +25.64 | 42.60% | 68.28% |
| Sol_R2 | SDS_EthanolBio_EN_Roche | 16 | 65.14% | 77.61% | 77.61% | +12.47 | 63.81% | 75.57% |
| Sol_R2 | SDS_Gasoline_EN_Phillips | 16 | 48.82% | 65.79% | 65.79% | +16.97 | 48.79% | 65.32% |
| Sol_R2 | SDS_Loctite406_DE_Henkel | 16 | 60.04% | 71.04% | 71.04% | +11.00 | 57.68% | 68.65% |
| Sol_R2 | SDS_Piryt_EN_AkzoNobel | 16 | 47.55% | 66.36% | 66.36% | +18.82 | 47.36% | 66.16% |
| Sol_R2 | SDS_SULFURIC_EN_Univar | 16 | 66.11% | 70.01% | 70.01% | +3.91 | 65.81% | 69.71% |
| Sol_R2 | SDS_Sodium_EN_Ricca | 16 | 52.72% | 73.09% | 73.09% | +20.37 | 52.72% | 73.09% |
| Sol_R2 | SDS_ecovio_PS1606_DE_BASF | 16 | 38.99% | 68.37% | 68.37% | +29.38 | 43.12% | 66.48% |
