# R2-r3: source-backed GT/scorer corrections, 280 Sol responses

The same **280 GPT-6.2 Sol responses** were rescored without model calls. Mean case **content F1 is 69.76%** (v2: 59.82%) and **fact F1 is 91.79%** (v2: 81.24%). PPE reaches **63.91/96.48%** content/fact; handling/storage **73.19/97.38%**. These are evaluation/GT corrections on identical generations, not an improvement produced by new model inference.

Published edition: `thematic-r2-r3-20261211`; policies `thematic-r2-r3-scoped-content-v3` and `thematic-r2-r3-scoped-facts-v3`. New GT: `ground_truth_thematic_r2-r3/`. Original generation schemas/prompts/YAMLs remain R2-r2. **result.md is unchanged and remains deferred until all other model arms finish.**

## Changes and bounds

Implemented in the new evaluator only: finite PPE topical aliases; structural numbering in source-heading contexts; symmetric inline-label versus scoped condition/detail/value records; finite source-parent aliases for overloaded whole handling/storage blocks; and scoped repeated unheaded PPE summaries. Contradictory heading/attribute scope taints ownership and cannot donate text. Generic summary grouping requires an explicit 8.3 heading or exact repeated-content evidence in an earlier Exposure Controls block within the same JSON; qualifiers, wrong topics and source-group labels remain protected.

Nine GT references were corrected in a new 131-file directory; 122 files remain byte-identical. Gasoline page furniture and Piryt compound spelling were corrected; Acetone/Loctite segmentation and heading ancestry aligned with source layout; Roche/Loctite glove conditions were structured; Gasoline printed labels and Linde/Ricca genuine repeated blocks retained. The projection preserves repeated source occurrences and does not infer a missing material, limit, instruction or heading from the opposite side.

Generation inputs remain frozen R2-r2: schemas, prompts, YAMLs, all original GT editions and all saved answers are untouched. The new references validate under the unchanged generation schemas. Their edition identifies evaluation data, not a new inference experiment. Existing generation launchers are not switched to this directory.

Exact matching boundaries and negative controls are in [CONTRACT.md](CONTRACT.md).

| Changed reference | Source-backed correction |
| --- | --- |
| Acetone_DE-EN_Roth_T906/World_Handling_and_Storage | PDF p5: join sentence fragment; sibling storage headings; route printed other advice. |
| EthanolBio_EN_Roche/World_Personal_Protection_Measures | PDF p4: six splash/full-contact detail/value records; retain both glove remarks. |
| Gasoline_EN_Phillips/World_Handling_and_Storage | PDF pp4–5: remove page furniture only; retain empty-container warning; preserve two printed inline labels. |
| Gasoline_EN_Phillips/World_Personal_Protection_Measures | PDF p6: preserve printed material label as heading/detail, with the same nitrile value. |
| CarbonDioxide_EN_Linde/World_Personal_Protection_Measures | PDF p8: route second printed footwear block as Other information; retain both occurrences. |
| Loctite406_DE_Henkel/World_Handling_and_Storage | PDF p4: represent the three separately printed safe-handling instructions as three items. |
| Loctite406_DE_Henkel/World_Personal_Protection_Measures | PDF p5: move printed glove-condition headings to scoped records; preserve both material values and all warnings. |
| Piryt_EN_AkzoNobel/World_Handling_and_Storage | PDF pp5–6: preserve compound hyphen and align whole mixed paragraph with existing prompt; retain source heading. |
| Sodium_EN_Ricca/World_Personal_Protection_Measures | PDF p3: retain both printed PPE triplets as topic records and map chemical-resistant gloves to hands. |

Exact before/after objects and SHA-256 values are in gt_changes.json. Source evidence is retained in the previous 29-page audit, paper_experiments/thematic_r2_ppe_storage_audit_20261211/.

## Overall and per theme

Case macro uses 256 defined cases. Content F1 increases by 9.93 pp and fact F1 by 10.55 pp. Content improves in 56 cases and is unchanged in 200 defined cases; facts improve in 61 and are unchanged in 195. No defined case becomes worse. All 200 cases outside PPE/handling-storage retain exactly the same primary/fact count triples and projected EM. The four older thematic contracts/GTs delegate/copy unchanged; they are not rerun here.

| Theme | Cases / defined | Content F1 v2 (%) | Content F1 R2-r3 (%) | Fact F1 v2 (%) | Fact F1 R2-r3 (%) |
| --- | --- | --- | --- | --- | --- |
| GHS labeling | 40 / 40 | 84.03 | 84.03 | 92.21 | 92.21 |
| First aid | 40 / 40 | 62.98 | 62.98 | 90.91 | 90.91 |
| Firefighting | 40 / 40 | 62.70 | 62.70 | 82.74 | 82.74 |
| Accidental release | 40 / 40 | 59.63 | 59.63 | 87.75 | 87.75 |
| Handling and storage | 40 / 40 | 38.31 | 73.19 | 68.67 | 97.38 |
| Personal protection | 40 / 40 | 35.21 | 63.91 | 57.64 | 96.48 |
| German TRGS 510 storage class | 40 / 16 | 100.00 | 100.00 | 100.00 | 100.00 |

Pooled rates answer a different weighting question than the headline case means:

| Metric | TP | FP | FN | Micro precision (%) | Micro recall (%) | Micro F1 (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Paragraph/item | 1462 | 896 | 682 | 62.00 | 68.19 | 64.95 |
| Sentence fact | 3598 | 310 | 286 | 92.07 | 92.64 | 92.35 |

Mean case content accuracy: 61.34%. Normalized projected EM: 80/280 (28.57%), including 24 correctly empty LGK cases. Equal-theme means: 72.35% content and 92.50% fact.

## Separating GT and scorer effects

Each row evaluates the exact same responses; the two middle rows are diagnostic combinations, not alternative published results. Effects interact and should not be added as independent percentage-point gains.

| Evaluation-only condition | Content F1 (%) | Fact F1 (%) |
| --- | --- | --- |
| Old scorer / old GT (reproduced baseline) | 59.82 | 81.24 |
| New scorer / old GT (diagnostic) | 66.84 | 89.75 |
| Old scorer / new GT (diagnostic) | 63.38 | 84.38 |
| New scorer / new GT (published) | 69.76 | 91.79 |

Reference totals change because genuine page furniture is removed, source fragments regrouped and printed glove-condition headings moved into explicit ownership metadata. No substantive condition or safety warning is discarded.

| Unit | Old GT units across 280 cases | R2-r3 GT units across 280 cases | Predicted units, both editions |
| --- | --- | --- | --- |
| Paragraph/item | 2136 | 2144 | 2358 |
| Sentence fact | 3896 | 3884 | 3908 |

Predicted primary AND fact unit totals remain unchanged in every individual case. The total predicted units are likewise unchanged. Raw response bytes and parsed data are not rewritten.

## PDF modes and prompts

| PDF mode | Prompt | Cases / defined | Content F1 (%) | Fact F1 (%) |
| --- | --- | --- | --- | --- |
| multimodal | zero-shot | 70 / 64 | 70.81 | 92.62 |
| multimodal | zero-shot-cot | 70 / 64 | 69.79 | 91.73 |
| pymupdf | zero-shot | 70 / 64 | 69.29 | 91.55 |
| pymupdf | zero-shot-cot | 70 / 64 | 69.13 | 91.27 |

Multimodal ZS has the highest observed content/fact mean, but the differences are descriptive, with one generation per cell. Do not rank models across different GT/scorer editions. Full theme-by-condition tables are in by_theme_condition.csv.

## Per document

| Paper SDS | Cases / defined | Content F1 (%) | Fact F1 (%) |
| --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 28 / 28 | 78.82 | 94.85 |
| SDS_CarbonDioxide_EN_Linde | 28 / 28 | 72.68 | 98.90 |
| SDS_Chlorine_EN_Hach | 28 / 24 | 90.90 | 97.33 |
| SDS_EthanolBio_EN_Roche | 28 / 24 | 60.01 | 78.82 |
| SDS_Gasoline_EN_Phillips | 28 / 24 | 64.13 | 91.88 |
| SDS_Loctite406_DE_Henkel | 28 / 28 | 53.84 | 88.54 |
| SDS_Piryt_EN_AkzoNobel | 28 / 24 | 55.80 | 90.72 |
| SDS_SULFURIC_EN_Univar | 28 / 24 | 47.64 | 95.34 |
| SDS_Sodium_EN_Ricca | 28 / 24 | 85.19 | 91.64 |
| SDS_ecovio_PS1606_DE_BASF | 28 / 28 | 86.43 | 89.20 |

## Verification, remaining errors and preservation

68 regressions pass, including the inherited v2 ownership guards, all 131 new and 131 old reference self-comparisons, projection purity/idempotence, exact glove condition/detail/value matching, scientific-value preservation, source-group protection, bounded field aliases and repeated-summary controls. The 280 historical v2 primary/fact count triples reproduce exactly; all 280 final primary/fact triples and EM flags agree with the new native offline evaluator. All 1120 rows of the four-combination attribution analysis are retained. The eight omissions and one rn-to-m error are individually verified to remain errors.

The eight confirmed Loctite/Univar respiratory ventilation omissions and the Loctite image-CoT rn-to-m error still produce FN; their exact final fact rows are saved in retained_real_errors.json. Literal Linde CO2/CO₂ and regularily/regularly variations remain strict transcription mismatches. Other routing differences, including unheaded specific-use/incompatibility moves, remain errors. No blanket cross-field credit exists.

Roche's image-CoT R2(C)/SR(C) scope remains protected; its interpretation versus the legacy unscoped PPE reference was not silently resolved by dropping the group. That ambiguous source-block policy remains a separate limitation. Source-preserving normalization is not a warrant to erase arbitrary headings, conditions or group labels. No new model run or causal test of the engineering-control exclusion was performed; the possible prompt contribution to missing ventilation text remains untested. The frozen generation prompt is unchanged.

Ordinary paragraph/item boundaries remain strict. Primary F1 can therefore be much lower than fact F1 when text is split or joined differently; the new edition does not turn primary scoring into sentence scoring. Known inline printed labels are projected as metadata to bridge the documented schema representation alternatives. Projected EM retains source-heading metadata and record structure and is not byte identity or a perfect-primary-F1 guarantee.

All 280 cases have complete saved responses and zero API/parse/schema failures. The 24 correctly empty LGK cases still have undefined content F1 and are excluded from the case means: 256 defined cases. There is one generation per document/theme/mode/prompt cell. Results concern the seven new themes, not the earlier four-theme or 16-section averages. No significance/model-ranking claim. Requested Low reasoning and usage are inherited unchanged: 6,901,062 prompt and 116,883 completion tokens, zero reported reasoning tokens, mean latency 8.11 s; no new generation/cost/timing measurement.

All 6,507 protected pre-existing files, including all 21 result-named Markdown files and the previous audit/scorer releases, remain byte-identical. Both journals were appended. Other model processes, manuscript/result tables, original outputs and generation configurations are untouched. No model or HTTP calls.

## Authoritative evidence

Published output: `paper_experiments/thematic_r2_r3_20261211/rescoring/20261211T121109.680952Z/`. It contains exact executed code snapshots, scorer_provenance.json, GT hashes, evaluation configuration, cases.csv/json, comparison.csv, ablation_cases.csv, unit_details.json, retained_real_errors.json, per-theme/mode/prompt/document CSVs and native_evaluation/. evaluation_receipt.json selects this output. Earlier preparation timestamps remain separate and are not the published result. The first checkpoint preceded the final repeated-summary guard; the second has the final counts but lacks the final execution snapshots/semantics description. draft_gt_build_1/ is an unused preflight copy, not a released GT root.

Release files include contract.py,scorer.py,runtime.py,build_gt.py,rescore.py,gt_changes.json,tests-summary-scope.log,README.md,CONTRACT.md,verification.json,verify.py,journal_receipt.json and manifest.json+sha256. Future combined evaluation must use this same coordinated edition for every model arm; automatic summaries from frozen generation launchers may still use earlier scorers. **Do not update result.md until the other model runs finish.**
