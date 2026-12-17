# Thematic R2-r4 GT and scorer v5: Carbon / GPT-Sol offline re-evaluation

2026-12-11. Current evaluation revision: thematic-r2-r4-scorer-v5-20261211. This is a new GT/scorer edition of the seven additional R2 themes, not the rejected R4 pilot or a numbered-section schema revision.

All 560 stored responses were re-evaluated, with no model or HTTP calls. Generation inputs remain frozen R2-r2. New reference directory: ground_truth_thematic_r2-r4 (131 valid files: 10 changed, 121 exact copies of R2-r3). New policies: thematic-r2-r4-scoped-content-v5 and thematic-r2-r4-scoped-facts-v5. Old reference/scorer releases, raw/parsed answers and results remain immutable; result.md remains unchanged.

## Conditions and unchanged generation provenance

280 responses/model: 10 frozen Paper SDS × 7 themes × PyMuPDF/multimodal × zero-shot/zero-shot-CoT, one repetition, requested reasoning low. Carbon google/gemini-4-carbon uses OpenRouter, temperature0/seed42; direct OpenAI gpt-6.2-sol omits temperature/seed. All paired prompt/layout/processing metadata match. Different providers, samplers and token/image accounting prevent a pure sampler-controlled comparison. No numbered-section Carbon batch is included.

## Matched old/new scores

Case-macro means, 256 defined cases/model plus 24 correct-empty LGK cases with undefined F1. No TN credit for absent optional fields. Content means exact paragraph/item units under canonical field/owner; facts use scoped sentence/item assertions with the disclosed exact partition alignment below. EM is projected structure-sensitive EM, not raw JSON-only compliance.

| Model | v4 content F1 (%) | v5 content F1 (%) | v4 fact F1 (%) | v5 fact F1 (%) | v5 projected EM | v5 fact TP / FP / FN |
|---|---:|---:|---:|---:|---:|---:|
| carbon | 73.81 | 78.85 | 94.05 | 97.06 | 130/280 | 3841 / 64 / 75 |
| sol | 69.76 | 73.24 | 91.79 | 94.00 | 91/280 | 3693 / 220 / 223 |

109 cases change (58 Carbon, 51 Sol); all other cases retain their scores. Paired content wins Carbon/Sol/tie:64/12/180; facts71/12/173. Carbon's macro fact advantage is3.06pp; much of the remaining difference still reflects source/field ownership. Do not treat four conditions of the same SDS as independent documents for significance.

## GT-only and scorer-only attribution

The same saved answers were evaluated under all four GT/scorer combinations. These aggregate effects are not additive because fixes interact.

| Evaluation | Carbon content / fact F1 (%) | Sol content / fact F1 (%) |
|---|---:|---:|
| R2-r3 GT + v4 scorer | 73.81 / 94.05 | 69.76 / 91.79 |
| R2-r4 GT + v4 scorer | 76.60 / 95.39 | 72.19 / 93.13 |
| R2-r3 GT + v5 scorer | 75.49 / 96.13 | 70.85 / 93.05 |
| R2-r4 GT + v5 scorer (final) | 78.85 / 97.06 | 73.24 / 94.00 |

## Implemented source-backed GT corrections

No field route, R1/R2 source-group inheritance, model spelling or missing graphic is silently changed. Every before/after JSON object, hash and audit finding is retained in gt_changes.json.

| Reference | Audit finding | Source correction |
|---|---|---|
| Gasoline_EN_Phillips/World_First_Aid_Measures.json | F14 | PDF pp2–3: remove issue date/status and decorative separator from thematic safety content only. |
| Gasoline_EN_Phillips/World_Accidental_Release_Measures.json | F14 | PDF pp2–3: remove issue date/status and decorative separator from thematic safety content only. |
| Acetone_DE-EN_Roth_T906/World_Firefighting_Measures.json | F02 | PDF p4: preserve printed compound vapour-air; GT incorrectly joined the line break. |
| Piryt_EN_AkzoNobel/World_Accidental_Release_Measures.json | F25 | PDF p5: preserve the printed non-emergency compound in the responder cross-reference. |
| Acetone_DE-EN_Roth_T906/World_GHS_Labeling.json | F05 | PDF p2: use actual label occurrence capitalization; classification-table occurrence is a different printed instance. |
| EthanolBio_EN_Roche/World_Firefighting_Measures.json | F12 | PDF pp2–3: retain the five printed combustion products as five items, including continuation across pages. |
| Gasoline_EN_Phillips/World_Firefighting_Measures.json | F15 | PDF p3: retain five NFPA legend lines; product dimension ratings 1/3/0 unchanged. |
| Loctite406_DE_Henkel/World_First_Aid_Measures.json | F20 | PDF p3: restore the printed instruction boundary after lösen; retain complete 1-to-3-day and subsequent instructions without adding punctuation. |
| Piryt_EN_AkzoNobel/World_Firefighting_Measures.json | F26 | PDF p4: preserve three source product items under the existing qualified introductory scope. |
| SULFURIC_EN_Univar/World_Firefighting_Measures.json | F29 | PDF p3: retain sulfur oxides, complete hazardous-gases sentence and Sulphuric acid as separate printed items. |

## Implemented scorer rules

* Finite whole-category aliases equate precautionary statements - prevention/response/storage/disposal with the short category names. Category, coupled H/P code/text and package ownership remain constraints. Bare CLP is a finite framework spelling alias; OSHA inheritance remains unresolved and unchanged.
* An acute accent functioning as an English possessive apostrophe before s is normalized; scientific primes, Unicode units, digits, comparators, case, source spelling and rn/m distinctions are preserved. No transliteration or semantic chemical/unit conversion is enabled.
* Exact printed labels may start a Text item/line or follow a completed sentence: Portable Containers in storage, Suggested protective materials in hand protection, Symptome/Gefahren/Behandlung in their first-aid fields, Für große Mengen/Bei Resten in cleanup/containment, and the finite decomposition-products introductory label. The label is retained as Context or typed detail/size; unknown qualifiers, contradictory attributes and meaningful R1/R2 groups are retained. Spill labels scope their own instruction, not subsequent unheaded disposal text. Bare labels without values are not discarded.
* Fact-only partition alignment applies only when complete normalized ordered text is identical in exactly the same narrative field and owner, and only unit/record boundaries differ. It does not award substring, partial-content, token-overlap, reordered text, wrong-field or wrong-qualifier credit. The equality gate is symmetric; matched TP units follow the fixed reference assertion partition. A model cannot inflate the reference denominator by splitting identical text more finely. References are never rewritten and missing content is never imputed. Primary paragraph scoring remains strict. In particular, three complete Sol Piryt product lists remain accepted despite joined versus separate product items.

This is a disclosed post-hoc measurement correction applied equally to both completed models, not a preregistered independent test. Source/GT evidence, finite rules, negative controls and all older results are available. The comparison gate necessarily compares two texts; the per-answer projector itself performs no GT/PDF I/O and has no model, document, filename, opposite-side or score-dependent branch.

## Per-theme results

| Theme | Carbon content F1 (%) | Sol content F1 (%) | Carbon fact F1 (%) | Sol fact F1 (%) | Carbon fact FN / FP |
|---|---:|---:|---:|---:|---:|
| DE_TRGS_510_Storage_class | 100.00 | 100.00 | 100.00 | 100.00 | 0 / 0 |
| World_Accidental_Release_Measures | 82.06 | 64.83 | 97.46 | 90.31 | 12 / 12 |
| World_Firefighting_Measures | 77.19 | 74.50 | 90.32 | 91.10 | 21 / 25 |
| World_First_Aid_Measures | 76.64 | 67.04 | 99.83 | 93.19 | 4 / 4 |
| World_GHS_Labeling | 92.28 | 85.25 | 96.53 | 93.15 | 22 / 3 |
| World_Handling_and_Storage | 72.05 | 73.19 | 98.71 | 97.38 | 9 / 13 |
| World_Personal_Protection_Measures | 64.42 | 63.91 | 98.33 | 96.48 | 7 / 7 |

## Per-document results

| Document | Carbon content / fact F1 (%) | Sol content / fact F1 (%) | Carbon fact FN / FP | Sol fact FN / FP |
|---|---:|---:|---:|---:|
| Acetone_DE-EN_Roth_T906 | 83.35 / 96.51 | 81.92 / 96.41 | 14 / 16 | 15 / 14 |
| CarbonDioxide_EN_Linde | 72.68 / 99.82 | 72.68 / 98.90 | 2 / 2 | 9 / 9 |
| Chlorine_EN_Hach | 92.67 / 98.10 | 90.90 / 97.33 | 6 / 4 | 6 / 11 |
| EthanolBio_EN_Roche | 77.94 / 95.83 | 67.37 / 85.28 | 0 / 3 | 18 / 22 |
| Gasoline_EN_Phillips | 85.09 / 99.57 | 71.21 / 94.70 | 8 / 0 | 40 / 35 |
| Loctite406_DE_Henkel | 59.82 / 92.06 | 56.90 / 90.33 | 18 / 16 | 33 / 27 |
| Piryt_EN_AkzoNobel | 79.04 / 99.39 | 58.32 / 93.24 | 10 / 4 | 60 / 54 |
| SULFURIC_EN_Univar | 54.47 / 99.76 | 52.48 / 97.97 | 2 / 0 | 11 / 7 |
| Sodium_EN_Ricca | 89.44 / 96.53 | 85.19 / 91.64 | 4 / 4 | 18 / 24 |
| ecovio_PS1606_DE_BASF | 94.76 / 94.00 | 93.43 / 93.66 | 11 / 15 | 13 / 17 |

## PDF mode and prompt results

| Model | Mode | Strategy | Content / fact F1 (%) |
|---|---|---|---:|
| carbon | multimodal | zero-shot | 79.50 / 97.97 |
| carbon | multimodal | zero-shot-cot | 79.56 / 97.14 |
| carbon | pymupdf | zero-shot | 77.95 / 96.30 |
| carbon | pymupdf | zero-shot-cot | 78.38 / 96.82 |
| sol | multimodal | zero-shot | 74.63 / 94.64 |
| sol | multimodal | zero-shot-cot | 72.81 / 93.58 |
| sol | pymupdf | zero-shot | 72.70 / 93.91 |
| sol | pymupdf | zero-shot-cot | 72.81 / 93.87 |

## Residual errors intentionally retained

Carbon's remaining139decisions (75FN+64FP) all trace to unchanged findings in the v4 source audit:104field/heading assignment,22graphic input loss,6literal-copy spelling,4empty-source labels,3Roche framework-scope decisions. All288previous Carbon decisions attributed to confirmed GT/representation/partition defects are resolved under the final policy. This is bookkeeping of decisions, not 288 independent new correct safety facts.

The22graphic text-mode FNs per model remain; corresponding image assertions remain TP (88 paired mode witnesses). All eight Sol Loctite/Univar respiratory ventilation omissions remain FN, while Carbon retains eight TP. Sol's Loctite rn-to-m defect and Roche PPE image-CoT zero from R2(C)/SR(C) source scope remain. Ricca generic Extinguishing_Media/Suitable_Media routing and Loctite general-PPE/hygiene classification are not aliased away. Source regularily/durchgefuehrt spelling remains in GT, despite model corrections. Unclear residual cleanup, source-hazard/combustion, skin/glove and storage/incompatibility field routes are unchanged.

## Verification and reproducibility

104 meaningful inherited/new regressions pass, including finite positive aliases, wrong category/package/material/condition/source-group negatives, missing/extra/reordered/changed text, multiplicity, reference-denominator invariance, no-I/O projection and all131new-GT schema/selfscore/idempotence checks. All560old score triples are reproduced,560new direct/native evaluations agree, and all560stored prediction projections are idempotent. Effective reference fact counts are fixed by the GT and checked identically across the two models; source-item restoration legitimately changes counts versus v4. Unit cardinality deltas and exact-partition witnesses are retained.

Use runtime.install_evaluation() with explicit v5 policy, ground_truth_thematic_r2-r4 and a fresh evaluation output directory for future completed model arms. Frozen generation YAMLs/prompts/schema/model settings remain unchanged and may still auto-evaluate under an older policy; compare all models using this same new edition. rescore.py is fresh-output-only and refuses to overwrite an existing export.

The inherited scope_candidate_tp_gain / fact_scope_candidate_tp_gain columns are legacy owner-agnostic lexical diagnostics, not official metrics or valid v5 upper bounds. Exact partition matching can make their raw signed differences negative; these diagnostics are excluded from the interpretation and must not be used to adjust scores. Archived development exports are explicitly labeled development_* / draft_* and are not the final comparison.

Durable files: gt_changes.json, gt_build.json, gt_hashes.json; contract.py,scorer.py,runtime.py,build_gt.py,rescore.py and code_snapshot/; tests.log and four regression modules; summary.json,paired_cases.csv,changed_cases.json/csv,unit_cardinality_deltas.json,evaluation_checks.json,retained_errors_and_tp.json,visual_mode_witnesses.json,remaining_fact_errors.json,remaining_carbon_classification.json,exact_partition_alignments.json; carbon/ and sol/ exact raw snapshots, cases, native reports, attribution cases and theme/document/condition CSVs; protected_before.json,result_files_before.json,journal_receipt.json,verification.json,verify.py,manifest.json+sha256. Source PDF page evidence remains frozen in the v4 audit. No manuscript or result.md edit.
