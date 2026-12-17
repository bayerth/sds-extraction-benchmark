# Thematic scorer v7: optional-null metadata correction

Implemented opt-in scorer v7, `thematic-r2-r5-scoped-content-v7` and
`thematic-r2-r5-scoped-facts-v7`. GT remains the existing R2-r5 edition;
all 131 reference files are byte-identical and schema-valid. Schemas,
R2-r2 prompts/system-v1, YAMLs, examples and generation settings are unchanged.

Cause: an optional metadata key explicitly set to JSON null produced a
present-but-empty scope, and could conflict with a meaningful heading-derived
route/condition. Absence and null then differed even though neither supplied
an assertion. The correction removes only whole JSON-null values of the ten
optional Passage metadata keys before inherited scope derivation:
Audience, Conditions, Context, Effect_Type, Exposure_Route, Material,
Protection_Detail, Rating_Dimension, Source_Headings and Spill_Size.
The whitelist exactly matches all five frozen narrative Passage schemas;
Text is the only required Passage key. Apply the same pure projection to
prediction and reference, with no document/model/GT-dependent exceptions.

Do not remove required Text=null, content fields, unexpected keys, list items,
empty arrays/strings/objects, false/zero, nested nulls, or literal strings
such as "null", "none", "n/a" and explicit unavailable/negative statements.
Nonempty qualifiers, wrong routes/fields, duplicate occurrences and unknown
headings remain meaningful. Other themes and the four-theme engine are
unchanged. No fuzzy, substring, scope-erasing or inferred-content credit.
Schema validation remains on original answers: a schema-invalid raw response
does not become schema-valid through scoring projection.

## Conditions and metric semantics

Offline evaluation of 840 immutable answers: E4B GGUF, Carbon and GPT-Sol,
280 each, the same ten Paper-SDS × seven new themes × PyMuPDF/images (150 dpi)
× Zero-shot/Zero-shot-CoT × one repetition. All requested reasoning=low,
max output=32768, Unicode retained and literal-null-only-v2. E4B GGUF Q4_K_M,
instance gemma-4-e4b-gguf, verified 131072 context; Carbon temperature=0;
Sol temperature/seed omitted as in the frozen generation protocol. E4B no
few-shot; any dynamic/fixed Single-shot pilots and 31B are outside this run.
No generation, catalog/client or network calls.

Case-macro F1 uses 256 defined cases per model. The same 24 correctly empty
LGK cases per model remain undefined and excluded, with no imputed perfect
F1. Fixed reference totals are 2200 primary items and 3916 facts per model;
reference weights, source occurrence multiplicity and GT remain unchanged.
EM is projected exact match and remains metadata/record sensitive.

## Overall v6/v7 comparison

| Model | Content F1 v6 → v7 (%) | Fact F1 v6 → v7 (%) | EM / 280 | Fact TP / FP / FN v7 |
| --- | --- | --- | --- | --- |
| e4b | 49.65 → 50.81 | 66.10 → 68.20 | 36 | 2415 / 1343 / 1501 |
| carbon | 79.17 → 79.17 | 97.33 → 97.33 | 133 | 3853 / 52 / 63 |
| sol | 74.31 → 74.31 | 94.81 → 94.81 | 96 | 3741 / 182 / 175 |

Only E4B changes: eleven answers contain 1184 JSON-null optional metadata
keys; ten metric rows improve. Carbon and Sol have no such null metadata,
so all 560 peer cases, including full primary/fact unit details, are identical
to v6. All three aggregate results reproduce the previously labelled unofficial
null-owner diagnostic, now through the uniformly tested v7 scorer. No selective
per-case diagnostic values were inserted into official reports.

E4B content F1 +1.16 pp; fact F1 +2.10 pp. Fact TP +107, FP -110, FN -107.
Three former FP units were generated solely by spurious Context_Conflict
metadata (two Ricca route conflicts, one ecovio spill-size conflict); they
are not lost source text. Raw text remains byte-identical. Univar/images/ZS
first aid changes from 0 to 100% fact F1 without adding any content.
There remain 1343 FP +1501 FN E4B fact decisions; these include genuine
extraction mistakes and unresolved representation/routing conventions.
Carbon stays at 52 FP +63 FN; Sol at182 FP +175 FN. No new source-level
classification of all E4B residual decisions is claimed.

The ranking remains Carbon > Sol > E4B for overall content/fact F1.
Do not interpret the scoring correction as improved model generation or as
validation of all remaining source/GT field conventions. One repetition only;
no significance claim. E4B remains at178 schema-invalid answers (2605 validator
findings); the stored parser-repaired Gasoline/images/ZS first-aid case remains
unaltered. Both peer schema counts remain zero. Literal "none"/"n/a" content,
Roche R1/R2 source-group ambiguity, graphic text-input losses, ventilation
omissions and unrelated heading/field rules are not altered by this revision.

## Per theme (40 cases/model)

| section | E4B content/fact F1 (%) | Carbon content/fact F1 (%) | Sol content/fact F1 (%) |
| --- | --- | --- | --- |
| DE_TRGS_510_Storage_class | 78.72 / 78.72 | 100.00 / 100.00 | 100.00 / 100.00 |
| World_Accidental_Release_Measures | 52.06 / 71.99 | 83.73 / 99.00 | 66.50 / 91.84 |
| World_Firefighting_Measures | 52.41 / 62.51 | 77.19 / 90.32 | 75.08 / 91.34 |
| World_First_Aid_Measures | 57.98 / 79.71 | 77.02 / 100.00 | 71.65 / 96.59 |
| World_GHS_Labeling | 55.59 / 60.86 | 92.28 / 96.53 | 85.25 / 93.15 |
| World_Handling_and_Storage | 33.85 / 60.57 | 72.05 / 98.71 | 73.19 / 97.38 |
| World_Personal_Protection_Measures | 41.78 / 69.35 | 64.42 / 98.33 | 63.91 / 96.48 |

## Per condition (70 cases/model)

| mode | strategy | E4B content/fact F1 (%) | Carbon content/fact F1 (%) | Sol content/fact F1 (%) |
| --- | --- | --- | --- | --- |
| multimodal | zero-shot | 52.20 / 69.29 | 79.82 / 98.24 | 75.62 / 95.36 |
| multimodal | zero-shot-cot | 47.47 / 66.17 | 79.88 / 97.40 | 73.74 / 94.29 |
| pymupdf | zero-shot | 50.75 / 70.26 | 78.27 / 96.57 | 73.71 / 94.86 |
| pymupdf | zero-shot-cot | 52.80 / 67.09 | 78.70 / 97.09 | 74.16 / 94.73 |

## Per document (28 cases/model)

| doc_id | E4B content/fact F1 (%) | Carbon content/fact F1 (%) | Sol content/fact F1 (%) |
| --- | --- | --- | --- |
| SDS_Acetone_DE-EN_Roth_T906 | 62.84 / 72.97 | 85.73 / 98.71 | 84.30 / 98.61 |
| SDS_CarbonDioxide_EN_Linde | 59.60 / 73.12 | 72.68 / 99.82 | 72.68 / 98.90 |
| SDS_Chlorine_EN_Hach | 73.76 / 77.27 | 92.67 / 98.10 | 90.90 / 97.33 |
| SDS_EthanolBio_EN_Roche | 56.83 / 65.06 | 77.94 / 95.83 | 67.37 / 85.28 |
| SDS_Gasoline_EN_Phillips | 22.27 / 49.89 | 85.09 / 99.57 | 72.17 / 95.09 |
| SDS_Loctite406_DE_Henkel | 46.20 / 68.00 | 59.82 / 92.06 | 60.33 / 92.20 |
| SDS_Piryt_EN_AkzoNobel | 16.38 / 53.30 | 79.68 / 99.68 | 58.99 / 94.17 |
| SDS_SULFURIC_EN_Univar | 44.31 / 85.65 | 54.47 / 99.76 | 52.48 / 97.97 |
| SDS_Sodium_EN_Ricca | 50.38 / 62.50 | 89.44 / 96.53 | 88.19 / 94.20 |
| SDS_ecovio_PS1606_DE_BASF | 69.66 / 72.02 | 94.76 / 94.00 | 93.43 / 93.66 |

## Changed E4B cases

| Document | Theme | PDF | Prompt | Fact F1 v6 → v7 (%) |
| --- | --- | --- | --- | --- |
| SDS_SULFURIC_EN_Univar | World_First_Aid_Measures | multimodal | zero-shot | 0.00 → 100.00 |
| SDS_Sodium_EN_Ricca | World_First_Aid_Measures | multimodal | zero-shot | 55.17 → 74.07 |
| SDS_CarbonDioxide_EN_Linde | World_Personal_Protection_Measures | multimodal | zero-shot | 0.00 → 55.56 |
| SDS_ecovio_PS1606_DE_BASF | World_Accidental_Release_Measures | pymupdf | zero-shot | 0.00 → 75.00 |
| SDS_Chlorine_EN_Hach | World_First_Aid_Measures | pymupdf | zero-shot | 77.78 → 88.89 |
| SDS_Acetone_DE-EN_Roth_T906 | World_Handling_and_Storage | pymupdf | zero-shot | 0.00 → 64.71 |
| SDS_CarbonDioxide_EN_Linde | World_Handling_and_Storage | pymupdf | zero-shot | 0.00 → 9.20 |
| SDS_Gasoline_EN_Phillips | World_Handling_and_Storage | pymupdf | zero-shot | 0.00 → 48.84 |
| SDS_Piryt_EN_AkzoNobel | World_Handling_and_Storage | multimodal | zero-shot-cot | 0.00 → 61.02 |
| SDS_SULFURIC_EN_Univar | World_Personal_Protection_Measures | pymupdf | zero-shot-cot | 0.00 → 92.31 |

## Verification and history

155 regression tests pass: 133 inherited plus 22 new tests, including all
39 narrative target fields, each optional key, symmetric null/absence
comparison, heading-derived scope, nonempty contradictions, unknown/nested
nulls, Text/null/string boundaries, multiplicity, purity, idempotence and no IO.
All 840 v6 baselines reproduced and all 840 new native/direct primary/fact
scores and EM agree. All 840 raw snapshots are exact; projection idempotence
verified on840 answers and131 GTs. Fixed primary/fact reference counts verified
for840 cases and matched across all280 model triplets. All131 GTs unchanged.

Historical evaluation/code/reference artifacts and all23 existing result-named
Markdown files, including result.md, are unchanged. Both journals are appended
with hash receipts. Generation launchers keep their frozen original auto-score
policies; use this revision's opt-in runtime for future offline comparisons.

Durable evidence: contract.py/scorer.py/runtime.py; tests.log and test_v7.py;
summary.json; changed_cases.json/csv; null_metadata_changes.json (all removed
key paths); optional_metadata_contract.json; gt_hashes.json;
unit_cardinality_deltas.json; null_conflict_witnesses.json;
schema_validity_unchanged.json; per-model cases, full unit decisions,
comparison_v6_v7.csv, theme/document/condition tables, exact raw_snapshot/ and
native_evaluation/; paired_cases.csv; evaluation_checks.json;
verification.json; protected_before.json; result_files_before.json;
journal_receipt.json; code_snapshot/; manifest.json and manifest.sha256.

