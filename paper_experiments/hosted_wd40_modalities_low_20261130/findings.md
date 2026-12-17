# Hosted WD40 low: PyMuPDF, PyMuPDF4LLM and multimodal

2026-11-30. Complete final96-case matrix:2models×3modes×4strategies×4sections.
All96saved final answers are usable and schema-valid after the existing parser;
95are raw-valid JSON. Luna/PyMuPDF/ZS/section16has the previously documented surplus
final brace,handled by the unchanged parser. No current API failures or new
manual parser recovery. Prior invocation/failure histories remain preserved.
No model requests or production-code/GT/schema/prompt changes in this analysis.

## Fixed conditions and control evidence

Requested aliases anthropic/claude-opus-5.5 and openai/gpt-6-luna through OpenRouter,
reasoning low,one repetition,max output16384,requested temperature0,system-v1,
V5a examples,unconstrained schema in prompt. Same frozen WD40revision09.10.2025/
0015,sections11/12/15/16,GT wd40-active-gt-r1-20261130,strict-v3/fact-v2.
Effective sampling and equal reasoning budgets across providers are not asserted.

SingleDE uses target-matched Desderman,FS adds Ethanol EN fixed11,FewFix uses
Desderman fixed15. Each condition below pools16cases; each strategy/mode pools4.
All32model/strategy/section triplets are complete. All96system hashes and target
text-length metadata match the frozen prepared payloads; example PDF/GT hashes
match. System prompts/examples match between plain PyMuPDF and multimodal for
all32paired conditions. User-message/image payload hashes and live resolved
backend/provider/version were not recorded per request; this is recorded-config
provenance,not a cryptographic proof of every transmitted byte.

PyMuPDF uses plain Page.get_text(sort=False); PyMuPDF4LLM2.1default Markdown
conversion affects target AND demonstration PDFs,including local RapidOCR when
invoked. Target text lengths50362versus54192. The40preseeded mode-cache files
remain hash-identical. Multimodal is configured for all16target pages as JPEGs at
150dpi/detail high,with plain-text examples; no native-file PDF upload. The
preparation's source/request/wire checks and image manifests remain intact.

All responses were reparsed with normalize_nulls WITHOUT to_ascii in NEW derived
files (unicode-preserved-v1). Parser,strict-v3 and fact-v2 are unchanged. Only24
section16data objects differ from initial scientific-unicode-v1 results:
23recover4TP/-4WV and1(Luna/P4LLM/FS/16)recovers3; total95strictTP/-95WV and
95factTP/-95FP/-95FN. Other72data objects are identical. Raw text,timestamps,
usage and source reports remain untouched. Existing Luna/PyMuPDF-low16scores
match its prior sealed Unicode evaluation exactly.

## Official homogeneous scores

These are the unchanged scoring-policy results. The separate spacing diagnosis
below is NOT included in this table or substituted for the official scores.

| Model | Input | Cases | Strict accuracy % | Fact F1 % |
| --- | --- | ---: | ---: | ---: |
| opus55 | pymupdf |16| 59.62 | 65.37 |
| opus55 | pymupdf4llm |16| 52.65 | 61.60 |
| opus55 | multimodal |16| 60.74 | 66.10 |
| luna | pymupdf |16| 80.84 | 69.06 |
| luna | pymupdf4llm |16| 60.14 | 69.02 |
| luna | multimodal |16| 63.56 | 74.60 |

Luna: multimodal improves pooled factF1 by5.55pp versus PyMuPDF but reduces strict
accuracy by17.28pp. P4LLM's factF1 is effectively unchanged(-0.04pp),while strict
falls20.70pp. Opus: multimodal has a small pooled gain(+1.13ppstrict,+0.72ppfact);
P4LLM falls6.97ppstrict/3.77ppfact. These do not imply a universal modality ranking.

### Strategy results: strict / fact F1 %

#### opus55

| Strategy | PyMuPDF | PyMuPDF4LLM | Multimodal |
| --- | ---: | ---: | ---: |
| zero-shot | 62.11 / 66.79 | 54.19 / 59.11 | 64.97 / 69.30 |
| single-shot-de | 59.95 / 67.56 | 53.47 / 61.98 | 56.84 / 63.00 |
| few-shot | 57.68 / 64.53 | 57.02 / 62.26 | 57.72 / 63.50 |
| few-fix-shot | 58.72 / 62.64 | 46.44 / 63.20 | 63.49 / 68.59 |

#### luna

| Strategy | PyMuPDF | PyMuPDF4LLM | Multimodal |
| --- | ---: | ---: | ---: |
| zero-shot | 81.78 / 69.17 | 58.80 / 66.01 | 66.71 / 79.68 |
| single-shot-de | 77.86 / 66.04 | 59.56 / 68.18 | 61.62 / 73.85 |
| few-shot | 77.56 / 67.31 | 59.31 / 69.83 | 67.78 / 75.56 |
| few-fix-shot | 86.40 / 73.96 | 62.95 / 72.08 | 58.28 / 69.43 |


Luna's highest fact condition is multimodal/Zero-shot79.68%; its highest strict
condition is PyMuPDF/FewFix86.40%. Opus's highest fact AND strict condition here
is multimodal/Zero-shot69.30%fact/64.97%strict. Choosing each model's best-looking
strategy is not a controlled common-strategy comparison; all24rows are retained.

Luna multimodal fact improves versus PyMuPDF for ZS,SingleDE and FS,but declines
for FewFix(73.96→69.43%). Opus multimodal improves ZS/FewFix fact but reduces
SingleDE/FS. FewFix's favorable Luna/PyMuPDF-low result therefore does not transfer
to every mode. Keep section15control separate from11/12/16transfer results;
strategies.csv includes transfer-only scores for all24conditions.

### Paired modality contrasts versus PyMuPDF

| Model | New input | Strict delta pp | Fact delta pp | Fact improved / declined / tied cases |
| --- | --- | ---: | ---: | --- |
| opus55 | pymupdf4llm | -6.97 | -3.77 | 3 / 8 / 5 |
| opus55 | multimodal | +1.13 | +0.72 | 6 / 5 / 5 |
| luna | pymupdf4llm | -20.70 | -0.04 | 9 / 6 / 1 |
| luna | multimodal | -17.28 | +5.55 | 10 / 6 / 0 |

These are descriptive paired differences,not significance tests. A few common
source/layout conventions affect many correlated fields and multiple strategies.

### Per-section results: strict / fact F1 % (four strategies pooled)

#### opus55

| Section | PyMuPDF | PyMuPDF4LLM | Multimodal |
| --- | ---: | ---: | ---: |
| 11 | 46.42 / 47.34 | 41.99 / 40.51 | 47.46 / 48.15 |
| 12 | 45.35 / 29.66 | 27.74 / 23.83 | 48.25 / 31.97 |
| 15 | 69.44 / 46.51 | 72.22 / 50.00 | 72.22 / 47.62 |
| 16 | 99.23 / 99.12 | 96.91 / 96.92 | 98.97 / 98.46 |

#### luna

| Section | PyMuPDF | PyMuPDF4LLM | Multimodal |
| --- | ---: | ---: | ---: |
| 11 | 85.62 / 49.92 | 51.83 / 54.64 | 52.37 / 63.03 |
| 12 | 49.09 / 44.93 | 45.18 / 48.26 | 54.20 / 52.68 |
| 15 | 73.61 / 42.86 | 68.06 / 55.17 | 66.67 / 57.47 |
| 16 | 95.49 / 96.58 | 91.37 / 90.27 | 94.97 / 93.81 |


Opus section16is close to reference-perfect(96.92–99.12%factF1),whereas section11/12
scores are much lower. Its lower aggregate score cannot be described simply as
failure to read the PDF. Likewise Luna's P4LLM strict collapse is concentrated in
record alignment rather than the selected numerical measurements.

## Selected numeric content and structural effects

The numerical probe covers9section11studies and9section12ecotoxicity rows per
model/mode/strategy:432reference numeric rows/values and216ecotoxicity durations.
423have exact explicit tuple matches (source substance,test type/species,value,
and duration where printed),using only whitespace folding. The remaining9are
Opus/P4LLM/FewFix/12: endpoints are longer strings such as
12.1.Toxicity to fish: NOELR instead of NOELR; the numeric values,units,explicit
substance/species/durations match and the original endpoint token is retained.
No missing numerical value was found in this selected set. Reference-null cells
are not certified by this check; added labels and unreviewed content can still
be wrong. This is not a full semantic completeness or hallucination audit.

Other material observations:
- Opus often represents nonnumeric tests/assessments narratively rather than
  repeating every row in Test_Results. Its PyMuPDF/section11has18–21matched GT
  rows out of38and no extra rows;17–20reference rows are structurally missing.
  Many associated assertions remain in narrative arrays with explicit substance
  prefixes. Section12also adds labels into Notes or prefixes Parameter values.
  These scope/grouping differences penalize the reference metrics despite
  retained measurements. They are not automatically harmless or automatic TPs.
- Luna/PyMuPDF/11matches36–38reference records,while multimodal matches18–22.
  The multimodal answers often place unavailable product assessments or other
  nonnumeric content into narrative arrays. Thus strict loss can coexist with
  improved reference-fact matching and correct numeric values.
- Narrative duplication/placement remains a convention issue: the reference
  expects particular structured AND narrative coverage,while schema descriptions
  also ask not to repeat table text. The present run does not revise either GT
  or the interpretation of these competing instructions.
- Statement/abbreviation relocation,national statements in a general rather than
  national array,revision/header scope and optional qualifiers remain relevant
  errors beyond these selected probes. No blanket relabeling as extraction loss
  or as acceptable equivalence has been performed.

## Critical sensitivity diagnostic: product-label spacing

P4LLM text/answers sometimes contain WD-40® MULTI-USE PRODUCT -[Aerosol] while
the reference contains - [Aerosol]. This is a label-formatting difference; current
normalization folds whitespace runs but does not insert this missing space.
The product Substance identity therefore fails,creating whole-record FN/FP
cascades. It is an important limitation when interpreting the official ranking.

In a SEPARATE unscored counterfactual,deep-copy predictions and change ONLY the
space between -and[Aerosol] in qualifying structured Substance cells. No source
response,GT,schema,normalizer,parser or official evaluation is modified. This is
not a proposed general chemical-name equivalence rule or a new accepted policy.

| Model / P4LLM | Changed product cells | Official strict % | Diagnostic strict % | Missing records official / diagnostic |
| --- | ---: | ---: | ---: | --- |
| opus55 | 19 | 52.65 | 56.04 | 118 / 106 |
| luna | 75 | 60.14 | 84.29 | 101 / 38 |

Luna's P4LLM strict ranking can reverse under this one formatting treatment:
60.14→84.29%,above its unmodified PyMuPDF aggregate80.84%. The study therefore
cannot attribute the20.70ppofficial strict drop wholesale to scientific extraction
failure or conclude that P4LLM is intrinsically inferior. spacing_diagnostic.json
preserves exact changed paths and diagnostic counts; all official scores above
continue using the frozen policy. No unit,number,qualifier or answer is repaired.

## Interpretation and next decision

The requested comparison is complete. There is no need to rerun these96answers
or add another model/input grid to characterize this batch. Luna/multimodal has
the strongest fact result and Luna/PyMuPDF the strongest strict result under the
current policy. Opus's mode differences are smaller and its low section11/12
scores are strongly affected by reference representation. These are development
findings on one SDS,not a universal model or SOTA ranking.

Before using strict differences as evidence for excluding an input pipeline,
the paper/protocol must explicitly distinguish source-content retention from
reference-layout/label conventions. A future decision on whitespace/label
normalization should be versioned and applied uniformly in a NEW evaluation,
using existing raw answers; do not silently replace these scores or change a
running historical contract. No such policy change was implemented here. Keep
strict/fact tradeoffs visible rather than select the metric after seeing winners.

## Usage and provenance limits

Opus reports0reasoning tokens for all48responses even though invocation configs
request low. Luna reports3436/3062/3552for PyMuPDF/P4LLM/multimodal. These counters
are descriptive; Opus's0does not establish disabled thinking,and same low labels
do not establish equal reasoning budgets. Effective sampling/provider routing,
resolved backend version and live image payload counts are not independently
recorded. Token totals and SDK latencies in conditions.csv are not controlled
speed/cost trials,especially across different tokenizers,vision inputs and caches.

## Existing transport-code drift: documented,not overwritten

The current src/connectors/pdf_connector.py differs from the frozen64-case plan:
it adds optional service_tier/extra_body request support. This change predates
this analysis; no code was restored or edited here. All12saved invocation configs
have neither option configured. Parser/workflow,normalization,strict scorer,fact
scorer and evaluation runner hashes are unchanged; native and independent96-case
scores reproduce,and the16previous Luna/PyMuPDF-low tuples match its archive.

The legacy generation-plan guard would now refuse a new/resumed invocation
against the current code tree. Do not edit the old plan hashes or automatically
revert user code. If a legacy local run must resume,use its archived compatible
implementation or prepare an explicitly new revision; that is separate from
this completed offline evaluation. verification.json records both connector
hashes and the unchanged evaluation implementation. code_diff.patch archives
this preexisting transport-only difference.

## Verification and durable evidence

96initial and96Unicode score tuples independently reproduce and match native
strict/fact CSVs. All96post-parser outputs validate;95raw JSON and1existing
repair are distinguished. The709copied raw/metadata/initial-report/cache files
remain byte-identical to their live sources. Frozen inputs and40seeded caches
match. Fifteen historical packages/4823files remain intact. No model calls,root
code/GT/schema/prompt/local-runtime/output/lock changes were made by this task.

sources/,initial_evaluations/,cache_snapshots/,inputs/,derived/,evaluations/,
controls.csv,cases.csv,strategies.csv,sections.csv,paired_triplets.csv,
mode_contrasts.csv,numeric_probes.json,record_counts.json,spacing_diagnostic.json,
comparison.json,verification.json,code/metadata snapshots and manifest/archive
preserve the complete evidence. Both journals include conditions,per-document
results,tables,limitations and durable references. Original evaluations stay
historical; this new package is the homogeneous Unicode comparison.
