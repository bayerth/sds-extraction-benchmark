# Local Qwen4 Low versus None with scorer v7

Both local Qwen4 35B A3B runs used GGUF Q4_K_S, llama.cpp, 132,096 context tokens, temperature 0, seed 42 and a 32,768-token output limit. The 660 pairs share the same R2-r2 system and user content, the ten SDSs, eleven themes and three prompting strategies. The None deployment used the empty closed thinking prefill. The Low deployment used a verified load-time template without that prefill. We scored both deployments with R2-r5 references and v7. Both arms include all 660 responses. One archived None text answer failed JSON parsing and keeps its native zero fact F1 and zero projected EM.

Mean fact F1 uses pairs with both scores defined. Pooled fact F1 combines fact counts. Projected EM gives each complete case one binary score. The paired difference is Low minus None, with pointwise 95% document bootstrap intervals from 20,000 draws (seed 20261213).

| Input | Defined F1 pairs | Fact F1 None → Low (%) | Fact delta (pp) | EM None → Low | EM delta (pp) |
| --- | --- | --- | --- | --- | --- |
| Text | 312 | 76.71 → 81.27 | +4.56 [+0.72, +8.48] | 45/330 → 51/330 | +1.82 [-0.31, +4.24] |
| Images | 312 | 79.45 → 82.73 | +3.28 [-0.44, +6.79] | 46/330 → 60/330 | +4.24 [+1.52, +6.97] |
| All | 624 | 78.08 → 82.00 | +3.92 [+0.42, +7.10] | 91/660 → 111/660 | +3.03 [+1.06, +5.00] |

| Input | Pooled fact F1 None → Low (%) | Valid None → Low | Median seconds None → Low | Populated-case EM delta (pp) |
| --- | --- | --- | --- | --- |
| Text | 72.48 → 77.75 | 312 → 322 | 15.23 → 22.36 | +1.92 [-0.33, +4.58] |
| Images | 76.31 → 80.14 | 309 → 325 | 65.85 → 74.25 | +4.49 [+1.60, +7.37] |
| All | 74.40 → 78.93 | 621 → 647 | 36.27 → 48.10 | +3.21 [+1.11, +5.29] |

## Results by input mode and prompt

| Condition | Fact F1 None → Low (%) | Paired fact delta (pp) | EM None → Low | Paired EM delta (pp) |
| --- | --- | --- | --- | --- |
| Images CoT | 78.28 → 84.20 | +5.92 [+1.70, +10.00] | 13/110 → 13/110 | +0.00 [-3.64, +3.64] |
| Images SS | 82.03 → 85.71 | +3.68 [+0.52, +6.85] | 21/110 → 29/110 | +7.27 [+2.73, +12.73] |
| Images ZS | 78.04 → 78.27 | +0.23 [-5.83, +6.11] | 12/110 → 18/110 | +5.45 [+2.73, +8.18] |
| Text CoT | 76.41 → 80.22 | +3.81 [-4.38, +11.17] | 13/110 → 15/110 | +1.82 [-1.82, +5.45] |
| Text SS | 81.02 → 83.90 | +2.88 [-0.74, +6.63] | 19/110 → 23/110 | +3.64 [-2.73, +10.00] |
| Text ZS | 72.69 → 79.69 | +7.00 [+2.74, +11.11] | 13/110 → 13/110 | +0.00 [-3.64, +4.55] |

## Results by SDS

| Input and SDS | Fact pairs | Fact F1 None → Low (%) | EM None → Low |
| --- | --- | --- | --- |
| Images SDS_Acetone_DE-EN_Roth_T906 | 33 | 83.34 → 87.42 | 4/33 → 6/33 |
| Images SDS_CarbonDioxide_EN_Linde | 33 | 81.18 → 79.54 | 5/33 → 5/33 |
| Images SDS_Chlorine_EN_Hach | 30 | 75.68 → 85.91 | 6/33 → 7/33 |
| Images SDS_EthanolBio_EN_Roche | 30 | 84.51 → 80.20 | 4/33 → 7/33 |
| Images SDS_Gasoline_EN_Phillips | 30 | 70.44 → 79.89 | 4/33 → 6/33 |
| Images SDS_Loctite406_DE_Henkel | 33 | 72.22 → 82.26 | 3/33 → 7/33 |
| Images SDS_Piryt_EN_AkzoNobel | 30 | 81.05 → 81.71 | 3/33 → 3/33 |
| Images SDS_SULFURIC_EN_Univar | 30 | 89.86 → 82.71 | 5/33 → 6/33 |
| Images SDS_Sodium_EN_Ricca | 30 | 81.41 → 84.04 | 5/33 → 7/33 |
| Images SDS_ecovio_PS1606_DE_BASF | 33 | 75.38 → 83.40 | 7/33 → 6/33 |
| Text SDS_Acetone_DE-EN_Roth_T906 | 33 | 79.24 → 83.18 | 4/33 → 4/33 |
| Text SDS_CarbonDioxide_EN_Linde | 33 | 84.17 → 81.52 | 3/33 → 4/33 |
| Text SDS_Chlorine_EN_Hach | 30 | 77.14 → 84.46 | 5/33 → 7/33 |
| Text SDS_EthanolBio_EN_Roche | 30 | 73.13 → 68.31 | 5/33 → 7/33 |
| Text SDS_Gasoline_EN_Phillips | 30 | 65.50 → 74.05 | 3/33 → 3/33 |
| Text SDS_Loctite406_DE_Henkel | 33 | 75.97 → 82.36 | 5/33 → 4/33 |
| Text SDS_Piryt_EN_AkzoNobel | 30 | 77.61 → 86.54 | 3/33 → 3/33 |
| Text SDS_SULFURIC_EN_Univar | 30 | 90.70 → 86.79 | 7/33 → 7/33 |
| Text SDS_Sodium_EN_Ricca | 30 | 63.25 → 80.44 | 4/33 → 7/33 |
| Text SDS_ecovio_PS1606_DE_BASF | 33 | 79.18 → 84.41 | 6/33 → 5/33 |

The v7 reference-fact counts differed between arms in 0 pairs. The output ledger retains native v7 counts and the reference-count audit. The intervals measure sensitivity to the sampled SDSs with one generation per condition. Latency describes the observed serving sessions.

[Case ledger](cases.csv) · [Summaries](summary.csv) · [Contrasts](contrasts.csv) · [Evidence hashes](sources.json)
