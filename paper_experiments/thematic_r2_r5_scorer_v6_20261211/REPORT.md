# Thematic R2-r5 / scorer v6: source-backed offline correction

Implemented thematic GT R2-r5 and opt-in scorer v6; generation schemas,
R2-r2 prompts/system-v1, examples and YAMLs remain frozen. This is a new offline
evaluation edition, not a model rerun or a section-schema revision.
560 stored answers (280/model): ten Paper-SDS × seven new themes × PyMuPDF/images
(150 dpi) × Zero-shot/Zero-shot-CoT × one repetition. Historical reasoning=low,
max output=32768; Carbon temperature=0, GPT-Sol sampler temperature/seed omitted
as in its frozen configuration. Unicode preservation and inherited typography,
null and scope policies remain active. No model or network calls.

Two GT corrections only (131 valid references: 2 changed, 129 byte-identical):
- Roth acetone release, PDF p4: move the complete explicitly headed
  “Other information relating to spills and releases” row from Cleaning_Up
  to Other_Information. Both disposal and ventilation sentences retained.
- Piryt first aid, PDF p4: move the standalone “See toxicological information
  (Section 11)” row from Treatment to Other_Information. Original Text,
  Source_Headings, other rows and multiplicity unchanged.

Finite representation rules, applied symmetrically within the existing field:
- Symptoms: Auge/Eye contact, Haut/Skin contact, Atemwege/Inhalation can be
  inline labels, source/context labels or agreeing Exposure_Route metadata.
  Preserve other qualifiers and contradictions; no Following_* ↔ Symptoms alias.
- Fire_Ratings: remove only a complete Health/Flammability/Instability prefix
  before a single 0–4 value when the declared/derived dimension agrees and
  Source_Headings explicitly identify NFPA. Wrong values, dimensions, legends,
  stars, extra qualifiers and other fields remain distinct.
- Symptoms: an internal colon following exactly “Adverse symptoms may include
  the following” can become a sentence boundary. Retain every word, including
  “may”. The inherited complete-text-exact partition alignment requires equal
  ordered text under the same field and owner; the reference partition fixes
  the number of facts. No substring, partial, reordered or inferred credit.

Source evidence: thematic_v5_routing_audit_20261211, findings A01/A08 and R04.
No broad R01/R02 routing map, R1/R2-group inheritance, GHS target/framework
closure, generic field alias or combined Skin/Hand rule was introduced.

## Overall

Macro F1 uses the same 256 defined cases/model; 24 correctly empty LGK
cases remain undefined and excluded. These are case means, not pooled micro F1.
Each model still has exactly 3916 reference facts across 280 cases. Primary
reference items rise from 2192 to 2200 through source-preserving splitting of
Ricca's multi-route symptom paragraph; its fact count is unchanged. Projected
EM remains sensitive to metadata/record structure and is reported as a count.

| Model | Content F1 v5 → v6 (%) | Fact F1 v5 → v6 (%) | Projected EM v5 → v6 | Fact TP / FP / FN v6 |
| --- | --- | --- | --- | --- |
| carbon | 78.85 → 79.17 | 97.06 → 97.33 | 130 → 133 | 3853 / 52 / 63 |
| sol | 73.24 → 74.31 | 94.00 → 94.81 | 91 → 96 | 3741 / 182 / 175 |

## GT-only and scorer-only attribution

| Model | Reference/scorer combination | Content F1 (%) | Fact F1 (%) |
| --- | --- | --- | --- |
| carbon | R2-r4 / v5 | 78.85 | 97.06 |
| carbon | R2-r5 / v5 | 79.17 | 97.33 |
| carbon | R2-r4 / v6 | 78.85 | 97.06 |
| carbon | R2-r5 / v6 | 79.17 | 97.33 |
| sol | R2-r4 / v5 | 73.24 | 94.00 |
| sol | R2-r5 / v5 | 73.56 | 94.27 |
| sol | R2-r4 / v6 | 73.99 | 94.54 |
| sol | R2-r5 / v6 | 74.31 | 94.81 |

## Per theme (40 cases each)

| section | Carbon content F1 (%) | Carbon fact F1 (%) | Sol content F1 (%) | Sol fact F1 (%) |
| --- | --- | --- | --- | --- |
| DE_TRGS_510_Storage_class | 100.00 | 100.00 | 100.00 | 100.00 |
| World_Accidental_Release_Measures | 83.73 | 99.00 | 66.50 | 91.84 |
| World_Firefighting_Measures | 77.19 | 90.32 | 75.08 | 91.34 |
| World_First_Aid_Measures | 77.02 | 100.00 | 71.65 | 96.59 |
| World_GHS_Labeling | 92.28 | 96.53 | 85.25 | 93.15 |
| World_Handling_and_Storage | 72.05 | 98.71 | 73.19 | 97.38 |
| World_Personal_Protection_Measures | 64.42 | 98.33 | 63.91 | 96.48 |

## Per document (28 cases each)

| doc_id | Carbon content F1 (%) | Carbon fact F1 (%) | Sol content F1 (%) | Sol fact F1 (%) |
| --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 85.73 | 98.71 | 84.30 | 98.61 |
| SDS_CarbonDioxide_EN_Linde | 72.68 | 99.82 | 72.68 | 98.90 |
| SDS_Chlorine_EN_Hach | 92.67 | 98.10 | 90.90 | 97.33 |
| SDS_EthanolBio_EN_Roche | 77.94 | 95.83 | 67.37 | 85.28 |
| SDS_Gasoline_EN_Phillips | 85.09 | 99.57 | 72.17 | 95.09 |
| SDS_Loctite406_DE_Henkel | 59.82 | 92.06 | 60.33 | 92.20 |
| SDS_Piryt_EN_AkzoNobel | 79.68 | 99.68 | 58.99 | 94.17 |
| SDS_SULFURIC_EN_Univar | 54.47 | 99.76 | 52.48 | 97.97 |
| SDS_Sodium_EN_Ricca | 89.44 | 96.53 | 88.19 | 94.20 |
| SDS_ecovio_PS1606_DE_BASF | 94.76 | 94.00 | 93.43 | 93.66 |

## Per condition (70 cases each)

| mode | strategy | Carbon content F1 (%) | Carbon fact F1 (%) | Sol content F1 (%) | Sol fact F1 (%) |
| --- | --- | --- | --- | --- | --- |
| multimodal | zero-shot | 79.82 | 98.24 | 75.62 | 95.36 |
| multimodal | zero-shot-cot | 79.88 | 97.40 | 73.74 | 94.29 |
| pymupdf | zero-shot | 78.27 | 96.57 | 73.71 | 94.86 |
| pymupdf | zero-shot-cot | 78.70 | 97.09 | 74.16 | 94.73 |

## Verification and retained errors

133 regression tests pass (104 inherited + 29 new). Reproduced all 560
v5 baselines and verified all 560 new native/direct scores, exact raw snapshots,
and fixed reference fact counts. Projection idempotence verified on 560 answers
and all 131 new GTs. 320 PPE/storage/GHS/LGK cases remain entirely unchanged.
29 cases change in primary/fact/EM metrics (Carbon 12, Sol 17); only 25 change
fact counts. All 110 resolved old FN/FP decisions belong to R02/R03/R04
(Carbon 24, Sol 86). Every one of the remaining 472 decisions has its original
source-audit provenance; no newly encoded residual decision.

Preserved negative evidence: Sol ventilation FN=8, Carbon corresponding TP=8;
22 text-mode graphic FN per model, with the corresponding image-mode TP;
Sol rn→m transcription error and Roche R2 PPE fact F1=0. Ricca retains six
Following_Eye/Skin FN, six extra Symptoms FP, and four Wash-sentence FN plus
four General_Information FP. The R04-labelled residual 12 decisions are the
wrong-field/multiplicity half of that mixed Ricca case; no remaining failure
of the clear inline route representation rule is inferred from that label.

Remaining decisions: Carbon 63 FN + 52 FP =115; Sol 175 FN +182 FP =357.
They include unresolved source-field conventions and scope questions as well
as genuine omissions, transcription errors and graphic text-input losses;
these totals must not be presented as purely model extraction errors.
Carbon leads in 65 paired defined fact scores, Sol in 12, ties=179; for content
F1 the counts are 59/12/185. No statistical significance claim is made.

## Limits and history

These are post-hoc, source-audited evaluation corrections on stored test
answers. They improve scoring fidelity; they do not demonstrate better model
extraction or a new prompt. Reuse across the two models is uniform and
reference-independent at projection time. Exact partition matching is
reference-weighted and allows only complete ordered-text equality. The four
original themes are outside these 280-answer runs; their scoring engine is
unchanged. No conclusions about unfinished Gemma arms are added.

All historical evaluation/GT/audit artifacts are preserved. All 23 existing
result-named Markdown files, including result.md, remain byte-identical.
Concurrent unrelated work in the journals is retained by append-only receipts.
The archived development_before_heading_preservation directory is a discarded
local evaluation draft (non-route heading preservation corrected before this
release); it is not the final result.

## Durable artifacts

- gt_changes.json: both full before/after records and PDF/finding references.
- gt_hashes.json / gt_build.json: all 131 new references, schema checks and copies.
- summary.json: model totals, 2×2 attribution, per-theme/document/condition results.
- carbon/ and sol/: cases, comparison_v5_v6.csv, full unit decisions,
  native_evaluation reports and exact raw response snapshots.
- changed_cases.json, unit_cardinality_deltas.json: all changed metrics and units.
- resolved_v5_decisions.json, remaining_fact_errors.json, decision_transition.json:
  full old-to-new decision trace with the original audit finding/rule/category.
- retained_errors_and_tp.json, visual_mode_witnesses.json: omission and graphic guards.
- tests.log, evaluation_checks.json, verification.json: completed checks.
- code_snapshot/, protected_before.json, result_files_before.json, journal_receipt.json,
  manifest.json and manifest.sha256: release code and immutable historical evidence.
The obsolete scope-erasing candidate-gain diagnostic is retired (null per case,
omitted from aggregate tables); it does not support exact partition alignment.

