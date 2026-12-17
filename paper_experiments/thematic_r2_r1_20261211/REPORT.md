# Corrected thematic R2-r1 evaluation — final scorer v2

The confirmed contract mismatches are corrected in a separate schema/GT/prompt/scorer revision. **798 saved responses** were rescored across four legacy model arms and the new Sol R2 arm. The two historical E4B API failures remain excluded. There were **zero model calls or HTTP requests**; generation/client/network entry points were blocked during evaluation. Original responses, scores and contracts remain unchanged.

The new Sol R2 generation now scores **68.00% mean content F1 / 67.06% mean fact F1**, versus 50.85% / 50.80% under the original R2 policy. This is **rescoring fixed responses**, not improved generation. The corrected prompt has not yet been used for inference.

## Changes implemented

Canonical identifier role enums and finite legacy aliases now agree across schemas, GT, prompt and scorer. Explicit condition/method/citation roles, context-free qualitative grouping and bounded identical-result annotations are handled symmetrically. Positive GHS verdicts and Hach's three ATE atmospheres are represented consistently. Scope exclusions are explicit again; out-of-scope output is still penalized. Three Roth source-confirmed method/citation annotations were added. Literal descriptive scalar Assessment/Value placement for state, color, odor and form is covered in final scorer v2.

Two additional scorer defects were corrected: eligible rows now align by exact scoped overlap instead of constant tie weights; material constraints no longer have a single-row bypass. Unmatched measurements now use the same Value+Unit content-unit definition as matched measurements. See [precise rules and limits](CONTRACT.md), [source evidence](SOURCE_REVIEW.md), [full GT migration](reference_migration.json) and [isolated proofs](correction_proofs.json).

The first internal scorer v1 result (65.71% / 64.82% for Sol R2) is retained byte-for-byte, including its code, manifest and outputs. Final audit found the descriptive scalar field-placement issue; v2 adds that bounded correction without overwriting v1. Use evaluation_v2_receipt.json and scorer_v2.py for the final edition.

## All available responses

| arm | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Legacy_31B | 160 | 69.10% | 78.19% | 78.08% | +8.98 | 69.59% | 77.98% |
| Legacy_Carbon | 160 | 71.76% | 79.49% | 79.60% | +7.84 | 71.92% | 79.36% |
| Legacy_E4B | 158 | 38.04% | 43.59% | 43.62% | +5.58 | 38.68% | 43.70% |
| Legacy_Sol | 160 | 69.56% | 77.54% | 77.69% | +8.13 | 69.23% | 77.04% |
| Sol_R2 | 160 | 50.85% | 67.70% | 68.00% | +17.15 | 50.80% | 67.06% |

Legacy arms retain their original v3.1 generation; Sol_R2 is the newly completed 160-case R2 generation. The middle column holds inherited R2 source assertions under the new representation/scorer. Corrected GT additionally includes the three Roth annotations. Verdict/atmosphere splits and typed field migration apply symmetrically in both new-policy columns. No prompts were regenerated.

On the exact common 158-case subset per arm, results are:

| arm | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Legacy_31B | 158 | 69.31% | 78.52% | 78.41% | +9.10 | 69.80% | 78.30% |
| Legacy_Carbon | 158 | 71.89% | 79.72% | 79.82% | +7.94 | 72.05% | 79.58% |
| Legacy_E4B | 158 | 38.04% | 43.59% | 43.62% | +5.58 | 38.68% | 43.70% |
| Legacy_Sol | 158 | 69.58% | 77.66% | 77.81% | +8.23 | 69.25% | 77.15% |
| Sol_R2 | 158 | 50.53% | 67.50% | 67.80% | +17.27 | 50.48% | 66.85% |

## New Sol R2 generation by theme

| section | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Identifiers | 40 | 36.18% | 67.83% | 67.83% | +31.65 | 36.18% | 67.83% |
| Physical_Chemical_Properties | 40 | 50.01% | 67.21% | 67.42% | +17.41 | 51.22% | 67.97% |
| Safety_Related_Properties | 40 | 68.76% | 70.84% | 71.84% | +3.08 | 67.77% | 70.85% |
| World_GHS_Classification | 40 | 48.46% | 64.92% | 64.92% | +16.47 | 48.03% | 61.60% |

All **176/176 identifier reference values are present with a correct canonical role**; identifier TP/FP/FN is **176/253/0**. This does not mean 100% extraction accuracy: the 253 additional identifiers still lower precision. The earlier normalization-only literal diagnostic (175 raw-identical values, one newline/space difference) remains valid. No wrong product/SDS role is repaired by matching a GT value.

## Input and prompt comparison for Sol R2

| mode | strategy | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| multimodal | zero-shot | 40 | 49.95% | 68.52% | 68.82% | +18.86 | 49.96% | 67.84% |
| multimodal | zero-shot-cot | 40 | 50.48% | 68.90% | 69.20% | +18.73 | 50.41% | 68.11% |
| pymupdf | zero-shot | 40 | 51.01% | 66.19% | 66.48% | +15.47 | 51.03% | 65.74% |
| pymupdf | zero-shot-cot | 40 | 51.96% | 67.20% | 67.51% | +15.55 | 51.80% | 66.56% |

Small observed mode/strategy differences come from one generation per cell; they are not replicated evidence of a universal best configuration. The new coordinated prompt itself remains untested.

## Sol R2 document results

| doc_id | n | R2 F1 | R2-r1 / inherited GT | R2-r1 / corrected GT | Delta pp | R2 fact F1 | R2-r1 fact F1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 16 | 49.16% | 67.74% | 70.74% | +21.58 | 48.13% | 69.58% |
| SDS_CarbonDioxide_EN_Linde | 16 | 38.19% | 49.59% | 49.59% | +11.40 | 37.99% | 47.77% |
| SDS_Chlorine_EN_Hach | 16 | 41.79% | 67.43% | 67.43% | +25.64 | 42.60% | 68.28% |
| SDS_EthanolBio_EN_Roche | 16 | 65.14% | 77.61% | 77.61% | +12.47 | 63.81% | 75.57% |
| SDS_Gasoline_EN_Phillips | 16 | 48.82% | 65.79% | 65.79% | +16.97 | 48.79% | 65.32% |
| SDS_Loctite406_DE_Henkel | 16 | 60.04% | 71.04% | 71.04% | +11.00 | 57.68% | 68.65% |
| SDS_Piryt_EN_AkzoNobel | 16 | 47.55% | 66.36% | 66.36% | +18.82 | 47.36% | 66.16% |
| SDS_SULFURIC_EN_Univar | 16 | 66.11% | 70.01% | 70.01% | +3.91 | 65.81% | 69.71% |
| SDS_Sodium_EN_Ricca | 16 | 52.72% | 73.09% | 73.09% | +20.37 | 52.72% | 73.09% |
| SDS_ecovio_PS1606_DE_BASF | 16 | 38.99% | 68.37% | 68.37% | +29.38 | 43.12% | 66.48% |

## Interpretation and remaining limitations

Under the same corrected edition, old Sol answers score 77.69% / 77.04%, versus 68.00% / 67.06% for the new R2 answers. The content gap remains 9.69 percentage points. New Sol retains more reference content overall, but produces many additional claims. New pooled primary TP/FP/FN is 1859/1421/293; precision 56.68%, recall 86.38%, pooled F1 68.45%. These pooled rates differ from the 68.00% mean-case headline.

The corrected GT has 538 primary units, versus 535 for inherited assertions under the new policy and 524 under the original R2 policy. Word grouping, qualifiers and role splits change unitization; do not treat scores across these editions as a generation improvement.

Out-of-scope endpoint verdicts, reproductive-warning Notes violations, extra IDs, changed source wording and real omissions remain penalized. Roth's text ZS particle-characteristics omission remains an FN. Not every remaining difference is an independently confirmed extraction failure: strict wording, unresolved source/measurement ownership and inherited reference coverage outside this targeted audit can still contribute. No fuzzy semantic matching, unit conversion, GT-derived prediction repair or unrestricted row merging was added.

Original Sol R2 had 160/160 responses valid against its original schemas. After projection, 124/160 meet the newer constrained schema, with 36 identifier cases retaining unknown/out-of-scope Type entries. Those entries were preserved and penalized. This is not a new generation-validation rate. Projected EM remains 0/160.

## Verification and preservation

Final suite: 54 tests, including all 40 GT self-comparisons/schema validations, finite role/value cases, qualitative regrouping, condition/method/material swaps, Unicode/unit/comparator controls, ATE ownership, genuine omission and prompt opt-in checks. Full primary and fact counts from all 798 historical R2 cases reproduce exactly before applying the new policy. Independent CSV aggregation verifies every final primary/fact count and F1. All 800 raw snapshots, including the two excluded failure artifacts, match their parent copies exactly.

All 2487 protected historical files and the entire preliminary scorer v1 edition remain byte-identical. Both journals are appended, not replaced. The separate seven thematic R4 contracts, numbered-section protocols, active configurations and manuscript tables are untouched. For future generation use a fresh configuration/output root bound to this final contract and its coordinated prompt; never resume an old R2 extraction root under new inputs.

[Complete all-model/theme/condition/document tables](TABLES.md). Machine-readable rows, units, facts, records and projected answers are under:

`paper_experiments/thematic_r2_r1_20261211/rescoring/20261211T072556.323534Z/`
