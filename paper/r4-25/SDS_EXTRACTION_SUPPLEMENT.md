# SDS extraction: methodological decisions and supporting experiments

**Supplement to “Benchmarking Large Language Models for Safety Data Extraction”, manuscript R4.** This document reports the evidence behind the prototype and the choices in Sections 3–6. The development pilots used several generations of prompts, models and evaluators. Each comparison below uses the same scoring policy within its paired arms. Absolute scores from different pilots answer different questions. The main study uses one factorial design. Section 2 below maps the earlier analyses to the full design. Section S6 of the supplement covers the E4B MLX reasoning ablation. [Manuscript](R4-25.pdf) · [Analysis index and reproduction instructions](supplementary-thematic-R4.md)

## 1. Prototype, documents and thematic scope

Each request supplies one complete safety data sheet (SDS) and one of eleven reusable thematic schemas. A single SDS can express a fact in a paragraph, a table row or a heading that applies to several subsequent statements. The prototype therefore preserves source text and the association between each value and its material, condition or exposure route. Section-based experiments below informed development. The R4 benchmark evaluates whole-document thematic requests.

We used Gemma outputs on Merck Abamectin and WD-40 Multi-Use to develop the prompts and JSON schemas. For Merck Abamectin, a Gemma first-aid answer retained the instruction to flush the eyes but dropped its opening condition, “In case of contact”. For WD-40 Multi-Use, all eight inspected property responses retained both pressure–temperature pairs. In an offline control, reversing their row order preserved both matches, whereas exchanging their temperatures lost both. Counting pressure values alone would miss the latter error. [First-aid responses and reference excerpts](../../evaluation_results/first_aid_comparison/gemma_plain_pymupdf_review_20261110.md) · [Property audit and control](../../paper_experiments/s09_property_audit_20261210/Befunde.md)

The evaluation uses ten other SDS editions, eight English and two German, totalling 148 pages. Eleven themes yield 110 distinct document–theme targets. Of these, 104 contain annotated information and six have no explicit German storage class. Repeated prompts increase the number of responses, while the independent sample of documents remains ten. Earlier annotations were migrated into the thematic schemas and selected values checked against the PDFs. The narrative migration traced 591 text entries across 65 objects, including 15 development objects. This verifies transfer of existing text. An omission in both annotation versions would escape that check. The references have not undergone independent double annotation, which limits claims about safety or generalization to new suppliers. [Reference specification](../../paper_experiments/thematic_r2_r2_20261211/CONTRACT.md) · [Evaluation references](../../ground_truth_thematic_r2-r5/)

## 2. Models and comparable experimental arms

Gemma 4 E4B and Gemma 4 31B are [dense models](https://ai.google.dev/gemma/docs/core/model_card_4) of different sizes within one locally served family. We used GGUF Q4_K_M weights for both. GPT-6.2 Sol and Gemini 4 Carbon provide two commercial services that support both native text and page images. Provider, model family and serving choices vary together. We requested low reasoning effort for these four models. The two Gemma configurations used LM Studio, temperature zero and a requested context of 131,072 tokens. Carbon used OpenRouter at temperature zero. Sol used the direct OpenAI interface with provider sampling defaults.

We first used [Qwen4 35B A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), a sparse mixture-of-experts model, in the main evaluation after fixing the R2-r2 prompts and schemas. This permits a test of transfer beyond the models used during development. Architecture, development history and serving conditions differ together. The main comparison uses local Qwen4 at reasoning Low. [Section S7](supplementary-thematic-R4.md#s7-qwen4-35b-a3b-deployment-comparison) documents the local and API deployments at None. [Section S8](supplementary-thematic-R4.md#s8-local-qwen4-reasoning-ablation) documents the paired local change from None to Low.

The paper reports one response per document, theme, model, input mode and prompt strategy. The three strategies are zero-shot (ZS), single-shot (SS) and zero-shot chain-of-thought (ZS+CoT). The labels below preserve the history of the archived analyses.

| Archive label | Comparison | Cases and interpretation |
|---|---|---|
| A | E4B and Sol, 11 themes, text/images, ZS and SS | 880 responses. Each condition reuses the same 110 targets. |
| B | E4B, Carbon and Sol, seven themes, text/images, ZS and ZS+CoT | 840 responses. Panels A and B share 280 ZS controls. |
| C | All four models, four themes, text/images, ZS and ZS+CoT | Earlier thematic generation contract. Two missing E4B image responses leave 158 common cases per model, or 632 responses. |
| D | 31B, eleven themes, all six conditions | 660 responses, comprising 220 archived text ZS and SS responses and 440 further responses. |
| E | Five models, eleven themes, all six conditions | 3,300 responses, including the 2,100 distinct responses in A, B and D. |

The initial A–C snapshot held 2,072 distinct responses. Only A and B used the current prompts, contributing 1,440 unique responses. Adding D gave 2,100. An additional 80 responses each for E4B and Sol, 380 for Carbon and 660 for local Qwen4 Low completed the factorial design. The 632 responses in C remain separate because the prompts differed. Four 31B retries succeeded. Two E4B failures for Piryt *Safety-Related Properties* with image input (ZS and ZS+CoT) led to the exclusion of those two cases for each model in C.

[Panel definitions and missing cells](../../paper_experiments/thematic_manuscript_r4_20261213/design.csv) · [Case ledger](../../paper_experiments/thematic_manuscript_r4_20261213/cases.csv)

### Development pilot with NVIDIA Nemotron 3 Nano Omni

We excluded the local LM Studio configuration of `nvidia/nemotron-3-nano-omni` after frequent API failures and low field accuracy on the requests that reached scoring. The V4a pilot used Sections 11, 12, 15 and 16 of the Merck Abamectin SDS. It preceded the ten-document thematic evaluation. Each of the two labelled runs covered four sections, three input representations and three prompting strategies with three repetitions per combination. The third row is a separate set of saved requests.

| Saved run | Requests | API errors | Scored | Parse failures | Schema failures | Correct field decisions / total (accuracy) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `v4a-none` | 108 | 80 | 28 | 0 | 7 | 556 / 26,528 (2.10%) |
| `v4a-low` | 108 | 93 | 15 | 8 | 2 | 310 / 4,046 (7.66%) |
| `v4a` | 76 | 76 | 0 | — | — | Unavailable |

The V4a scorer (`record-aligned-sentence-presence-v3`) excluded API failures from field scoring and retained parse and schema failures among the remaining requests. It counted correct field decisions as true positives plus true negatives across all scored fields. The pilot used a different field definition from the thematic fact F1 in the main study.

The labels `none` and `low` identify saved runs. We could not verify the effective reasoning setting for each request. The scored subsets differed, and the error logs do not establish that all failures were timeouts. We therefore draw no conclusion about the effect of reasoning or other Nemotron deployments.

[Labelled runs](../../paper_experiments/v4a_multi_model_eval_20261123/summary.json) · [Separate saved set](../../paper_experiments/v4a_all_models_eval_20261123/summary.json)

### Reasoning settings in the Qwen 3.8 27B pilot

**Early observations, 17–19 November 2026.** In local tests on Merck Abamectin with Qwen 3.8 27B (`qwen/qwen3.8-27b`) and V3 prompts, we observed what appeared to be reasoning loops. At the time, we understood the default reasoning level to be `xhigh`. The requests do not record the effective level.

On 17 November, a Section 16 response revisited the same decisions about how to read a ratings table. The response reported 6,524 reasoning tokens and ended with 11,959 whitespace characters. The parser recovered a fragment describing the schema, and validation found 11 errors. Separate attempts on Sections 11 and 16 recorded no valid response after approximately 1,200 to 1,800 seconds. These records show repeated, unproductive generation in one saved response and failures to obtain a response in other attempts. They do not establish that generation would have continued indefinitely or that `xhigh` caused the failures.

**Subsequent comparison, 21 November 2026.** These observations prompted us to vary reasoning effort explicitly. With revised V4 prompts, we tested `none`, `low` and `medium` on four sections of the same SDS (11, 12, 15 and 16), two input modes and three prompting strategies. The levels refer to run labels. The earlier V3 observations cannot serve as a matched `xhigh` condition.

The request and error counts cover all 24 attempts per setting. Both accuracy columns use the 22 cases scored under all three settings. Two API errors under `none` removed the corresponding cases from all three accuracy calculations. The `medium` parse failure remained in the comparison with zero accuracy.

| Run label | Requests | API errors | Parse failures | Pooled field accuracy | Mean request accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| `none` | 24 | 2 | 0 | 4,619 / 6,481 (71.27%) | 63.07% |
| `low` | 24 | 0 | 0 | 4,296 / 6,633 (64.77%) | 64.51% |
| `medium` | 24 | 0 | 1 | 3,419 / 6,859 (49.85%) | 58.87% |

Pooled accuracy divides the sum of true positives and true negatives by all field decisions. Record alignment can change the number of decisions. Mean request accuracy gives each case equal weight. The highest pooled accuracy was observed with `none`, while `low` had the highest mean request accuracy. These historical field scores describe one development SDS. The thematic study uses a different scoring method and a different Qwen model (Qwen4 35B A3B).

[Historical audit](../../paper_experiments/qwen_historical_v3_failure_audit_20261202/findings.md) · [V3 response diagnostics](../../paper_experiments/qwen_historical_v3_failure_audit_20261202/degenerate_response.json) · [V4 comparison](../../paper_experiments/qwen_v4_medium_20261121/comparison.md) · [V4 counts](../../paper_experiments/qwen_v4_medium_20261121/comparison.json)

## 3. Why the main Gemma runs use four-bit weights

The precision pilot compared two deployments, GGUF Q4_K_M (4-bit) and MLX 8-bit. The runtime changed along with weight precision. Both requested low reasoning effort, but its effective mapping on MLX was unverified. Latency below is mean recorded time per matched request, in seconds.

| Checkpoint and coverage | Mean field F1, 4 → 8 bit | Mean fact F1, 4 → 8 bit | Mean latency, 4 → 8 bit |
|---|---:|---:|---:|
| E4B, 158 matched text/image and prompt cases | 35.29% → 33.43% | 35.83% → 33.25% | 24.08 → 10.74 s |
| 31B, interim subset of 22 matched ZS cases with text input | 69.51% → 72.18% | 68.94% → 71.02% | 192.56 → 275.25 s |

For E4B, field F1 improved on text under each prompt and fell on images under each prompt. The 8-bit deployment was faster in 136 of 158 pairs. For 31B it was slower in 21 of 22 pairs, taking about 43% longer on average. One *Physicochemical Properties* extraction for Roche gained 75 field-F1 points. Across the other 21 cases the mean slightly favoured 4-bit. These results motivated retaining one 4-bit deployment for both checkpoints. The 31B pilot covers only ZS on text. [E4B comparison](../../paper_experiments/thematic_v31_paper_low_20261209/evaluation/gemma_e4b_8bit_20261210/e4b/FINAL_COMPARISON.md) · [31B paired subset](../../paper_experiments/thematic_v31_paper_low_20261209/evaluation/gemma31b_mlx_8bit_20261210/31b/INTERIM_22.md)

**Criterion for a future 16-bit pilot.** We would consider this follow-up if a quantized configuration first exceeded 0.95 mean projected exact match (EM). This is a proposed experiment-selection criterion. It says nothing about safety for deployment. EM gives one binary decision per complete projected response. The earlier four-theme study (C) gave the following results on its 158 shared cases.

| Four-bit model | Exact responses | Mean EM | Gap to 95% |
|---|---:|---:|---:|
| E4B | 0/158 | 0.00% | 95.00 percentage points |
| 31B | 14/158 | 8.86% | 86.14 percentage points |

At this denominator, 151 exact responses would exceed 0.95. To reproduce the counts, retain rows with `common_to_all=True` and sum `projected_em` separately for `Legacy_E4B` and `Legacy_31B`. The two observed rates concern 4-bit models. The study reports no 16-bit result. [Case-level EM and inclusion flags](../../paper_experiments/thematic_r2_r1_20261211/rescoring/20261211T072556.323534Z/cases.csv)

## 4. Why the schema is supplied in the prompt

We compared prompt-only JSON generation followed by validation with API-enforced structured output on Abamectin Sections 11, 12, 15 and 16. Each model contributed eight paired requests. Qwen used text and images with a checking prompt. The two commercial models used native text with ZS and few-shot prompts. In the structured condition the API received the schema and the prompt referred to it. The comparison therefore includes both schema placement and API enforcement.

| Pilot model | Pooled field accuracy, prompt → API | Anchored fact F1, prompt → API | Mean latency, prompt → API |
|---|---:|---:|---:|
| Qwen 3.8 27B | 75.37% → 52.69% | Different fact policy | 300.58 → 249.55 s |
| GPT-6.1 Sol | 87.65% → 89.24% | 78.02% → 83.92% | 47.50 → 43.41 s |
| Claude Opus 5.5 | 83.31% → 87.67% | 77.67% → 75.68% | 32.43 → 49.90 s |

Both commercial models produced eight schema-valid raw responses per arm. Qwen's pooled field accuracy can be reconstructed from its correct decisions: (1,119 TP + 732 TN)/2,456 with the prompt and (872 TP + 566 TN)/2,729 with API enforcement. Extra and missing records can change that denominator. Agreement gains depended on model and metric. We chose the portable prompt-only protocol, retained raw completions and recorded parsing, repairs and schema validation separately. The Sol pilot used GPT-6.1, whereas the R4 thematic benchmark used GPT-6.2. [Qwen paired evidence](../../paper_experiments/qwen_v3a_structured_20261120/comparison.md) · [Sol pilot](../../paper_experiments/sol_abamectin_output_comparison_20261201/findings.md) · [Claude comparison](../../paper_experiments/claude_abamectin_output_comparison_20261201/findings.md)

## 5. Why the text baseline uses native PyMuPDF

The baseline concatenates native page text in document order using PyMuPDF with `sort=False`. In an early five-SDS first-aid test, Gemma E4B received the same ZS system prompt with each converter. Across 40 field decisions, PyMuPDF gave 26 correct (22 TP + 4 TN), Docling 16 (12 TP + 4 TN) and PyMuPDF4LLM 27 (23 TP + 4 TN). These are historical field decisions from an eight-field reference. [Five-document comparison, baseline/system-v1 rows](../../evaluation_results/first_aid_comparison/gemma_plain_pymupdf_review_20261110.md)

A second pilot on WD-40 crossed four sections with four prompt strategies, yielding 16 matched requests per model and converter at low reasoning effort. The Markdown path could change the conversion of demonstrations as well as target text.

| Model | Pooled fact F1, native / Markdown | Pooled strict accuracy, native / Markdown |
|---|---:|---:|
| Claude Opus 5.5 | 65.37% / 61.60% | 59.62% / 52.65% |
| GPT-6 Luna | 69.06% / 69.02% | 80.84% / 60.14% |

The native path kept preprocessing simple and gave comparable or higher fact F1 here. The strict scores were sensitive to spacing in a WD-40 product label: changing only that space in copies of the Markdown responses raised Luna's strict accuracy to 84.29%, reversing its strict-score ranking. This is why the manuscript bases the choice primarily on the fact comparison. [Converter comparison and spacing control](../../paper_experiments/hosted_wd40_modalities_low_20261130/findings.md)

We retained page images as a separate input mode. On page 4 of the Roth acetone SDS, native text and default PyMuPDF4LLM Markdown omitted a vector extinguisher icon. Docling located the picture but exported a placeholder in its default Markdown. Rendering preserved the visible symbol. This one-page diagnostic explains a difference in the evidence supplied to the model. The thematic study used born-digital PDFs at 150 dpi and did not isolate an OCR effect. [Pictogram diagnostic](../../paper_experiments/acetone_pictogram_extractors_20261202/README.md)

## 6. Prompts, parsing and field attribution

ZS supplies the entire SDS and the requested schema. SS adds one fixed, theme-matched text example from German desderman or English PanReac acetic acid, also for image requests. These documents, products and suppliers are distinct from the evaluation set. ZS+CoT appends instructions to locate passages, assign each fact to its material and field, verify the records and return the final JSON. For the Univar *First Aid Measures* requests, the reconstructed system-message fingerprints are `a5b75ce65faf` (ZS) and `ed292bed4f2a` (ZS+CoT). [Example assignments](../../paper_experiments/thematic_dynamic_single_shot_20261211/manifest.json) · [*First Aid Measures* instructions](../../prompts/thematic/r2-r2/World_First_Aid_Measures.txt) · [Prompt builder](../../paper_experiments/thematic_r2_r2_20261211/runtime.py) · [Complete checking instruction](../../paper_experiments/thematic_r2_r2_20261211/zero-shot-cot.txt)

We score every parsed response, including objects that fail schema validation. For E4B, SS raised the number of valid objects from 41 to 74 of 110 text responses and from 34 to 73 image responses. Mean fact F1 moved by +3.65 and −0.26 percentage points respectively. [Condition totals](evidence/summary.csv)

For the main comparison, we replayed the [JSON parser](../../src/sds_workflow.py) on the 3,300 archived responses in the [case ledger](evidence/cases.csv), including ZS+CoT. We checked each response file against its SHA-256 digest and used the local Qwen4 Low receipts. The counts below exclude the separate MLX comparison. Each response contributes to one column according to the final parser status. All responses yielded JSON objects. Schema validation is a separate step.

| Model | Direct | Markdown fence removal only | Repair | Failed |
|---|---:|---:|---:|---:|
| Carbon | 15 | 645 | 0 | 0 |
| Sol | 660 | 0 | 0 | 0 |
| 31B | 0 | 660 | 0 | 0 |
| Qwen4 | 525 | 135 | 0 | 0 |
| E4B | 0 | 656 | 4 | 0 |

[Supplement S10.2](supplementary-thematic-R4.md#s102-automatic-json-repair-in-four-e4b-responses) documents the four automatic repairs and the subsequent schema checks.

| Sol ZS *First Aid Measures* case | PDF text | Page images | Explanation |
|---|---|---|---|
| Linde carbon dioxide | 15 TP, 0 FP, 0 FN; fact F1 100% | 14 TP, 1 FP, 1 FN; 93.33% | The symptom statement on SDS p. 4 has the same meaning in both answers. CO₂ in the image response differs from the reference spelling CO2. |
| Univar sulfuric acid | 21 TP, 1 FP, 1 FN; fact F1 95.45% | 21 TP, 1 FP, 1 FN; 95.45% | Both responses assign the warning about irreversible eye damage to `Symptoms`. The reference places it under `Following_Eye_Contact`. |

For the Univar text response, content F1 and projected EM are both zero. The response divides five reference passages into 22 strings. Moving only the warning to the start of the eye-contact text in a diagnostic copy restores all 22 fact matches and the ordered normalized sentence sequences used by projected EM. Content F1 remains zero because none of the predicted strings equals a complete reference passage in its field. These cases demonstrate how to trace discrepancies. Their frequency and clinical importance require separate study. [Historical paired cases](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/paired_cases.csv) · [Scorer v7](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/scorer.py)

## 7. Aggregation, uncertainty and resource accounting

Table 5 reports projected exact match (EM) for each complete normalized document–theme response. All 110 responses per condition enter EM. Two structures can have no scorable facts and still disagree after projection. For instance, five E4B responses used an empty list in place of the expected empty structure for *German Storage Class*. The scorer assigned zero EM in those cases. An unparseable response against a populated reference also receives zero.

| Model | Exact / all responses | EM (%) | Exact / responses with reference facts | EM on populated targets (%) |
| --- | ---: | ---: | ---: | ---: |
| Carbon | 275 / 660 | 41.67 | 239 / 624 | 38.30 |
| Sol | 220 / 660 | 33.33 | 184 / 624 | 29.49 |
| 31B | 148 / 660 | 22.42 | 112 / 624 | 17.95 |
| Qwen4 Low | 165 / 660 | 25.00 | 129 / 624 | 20.67 |
| E4B | 61 / 660 | 9.24 | 30 / 624 | 4.81 |

The last column describes sensitivity to empty targets. Table 5 uses all responses for EM. [Case indicators](evidence/projected-em-cases.csv) · [Results and counts](evidence/panel-e-overview.csv)

Content F1 scores complete units; fact F1 scores smaller units in their field and context. A surplus occurrence is an FP and a missing occurrence is an FN. For both, F1 = 2TP / (2TP + FP + FN). Possible absent passages and values form an open set, so thematic unit-level TN and accuracy have no defined denominator. Six targets with no reference or predicted facts yield undefined F1 in each condition of the main study. Case means therefore cover 104 defined pairs per condition, while schema validity covers all 110. Pooling fact counts weights longer records more heavily. For E4B text, adding the demonstration increased pooled fact F1 by 7.94 points and mean case F1 by 3.65 points. [Score summaries](evidence/summary.csv)

Paired contrasts hold the document, theme and remaining conditions fixed. Exploratory 95% intervals resample all observations for a document together, using 20,000 draws of ten documents with replacement (seed 20261213). This preserves dependence among themes in one SDS. One generation per cell leaves run-to-run uncertainty unmeasured. The versions of the scorer and references are fixed within each comparison. In a historical v6 to v7 comparison, treating optional null metadata as omitted changed ten of 280 E4B scores in Panel B and raised mean fact F1 from 66.10% to 68.20% on the same responses. [Paired contrasts](evidence/contrasts.csv) · [Versioned scorer comparison](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/REPORT.md) The primary scorer is v8. See [Table S40](Supplement-R4-25.pdf#page=32).

Latency is recorded request time. Batch jobs without comparable request times are excluded from latency means. Recorded request times reflect concurrent workload. For the main study we report token counts and give the available E4B timings in a footnote to Section 5.1. [Text batch accounting](../../paper_experiments/thematic_dynamic_single_shot_sol_batch_20261212/README.md) · [Image batch accounting](../../paper_experiments/thematic_dynamic_single_shot_sol_images_20261212/README.md)
