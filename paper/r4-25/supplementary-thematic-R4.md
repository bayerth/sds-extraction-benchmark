# Supplementary material for thematic extraction

**Benchmarking Large Language Models for Safety Data Extraction**  
Thomas Bayer, Sören Berlinger and Jonas Grill, revision 4, 17 December 2026

The authors have released the project in the public [SDS Extraction Benchmark repository](https://github.com/bayerth/sds-extraction-benchmark). The [manuscript](R4-25.pdf) cites the [software](sds-project.bib) under the BibTeX key `sdsPipeline`. This index uses repository-relative links so it works in a local checkout. The release excludes supplier PDFs. Table 1 specifies the evaluated editions.

The primary R2-r5 analysis uses v8. See [S15](#s15-scoring-sensitivity) for the matched comparison. Original experiment reports and release checks below retain their historical scores.

## S1. Reproduce the analysis

The [25-page proof](R4-25.pdf) reports one fully crossed comparison of five models, eleven themes, ten documents, two input modes and three prompts (Table 3). The prompts are zero-shot (ZS), single-shot (SS) and zero-shot chain-of-thought (ZS+CoT). Section 6.4 uses subsets of this design. Section S2 documents the earlier four-theme study and the sequence of data collection. Table 5 gives the [overall and condition results](evidence/panel-e-overview.csv). Table 7 compares themes. The [full breakdown](evidence/panel-e-by-theme.csv) gives counts and scores by model, input, prompt and theme. See the [typeset supplement](Supplement-R4-25.pdf) for Tables S1–S43, including the MLX comparison in S6, the Qwen4 comparisons in S7–S8, the document comparisons in S9, token counts and parsing in S10, source position in S11, the property audit in S12 and the position contrasts by model, input and prompt in S13. [Section S14](Supplement-R4-25.pdf#page=28) shows the complete SS system prompt for Identifiers. Table 9 in the paper condenses Tables S10–S12. Each pair follows a fixed model order. Reversing a pair reverses the estimate and negates and exchanges the limits. The adjusted probability is unchanged.

The proof contains the [schemas](schemas_thematic_r2-r2/), [demonstration manifest](demonstrations/manifest.json) and [pairwise results](evidence/). Links beginning with two parent directories refer to the full project checkout. The [release guide](../../R4_GITHUB_RELEASE.md) describes the analysis environment and the scope of the checks. From the release root, run the following command to rescore the archived responses and rebuild the current results and both PDFs. For typesetting alone, follow the [build instructions](README.md).

```sh
python -B paper_experiments/r425_release_20261217/reproduce.py
```

### Historical analyses

The [historical v7 replay](../../paper_experiments/thematic_manuscript_r4_20261213/replay_release.py) reads saved responses and uses the original v7 scorer and aggregation functions. It recomputes all five Panel D CSV files and all seven MLX CSV files, including the Linde sensitivity analysis, and compares their bytes with the distributed tables. Original experiment scripts linked below also document generation-time checks that use the supplier PDFs.

The [analysis of A--C](../../paper_experiments/thematic_manuscript_r4_20261213/analyze.py) verifies the archived response hashes, prompt agreement in A, shared A/B controls, counts and case identities. It regenerates the table rows and document plot from saved scores without inference. The [file inventory](../../paper_experiments/thematic_manuscript_r4_20261213/sources.json) records SHA-256 digests. The [case ledger](../../paper_experiments/thematic_manuscript_r4_20261213/cases.csv) gives the response path, prompt fingerprint and fact counts. Count each digest once when reporting distinct responses.

| Material | Purpose |
| --- | --- |
| [Factorial design at the A/B snapshot](../../paper_experiments/thematic_manuscript_r4_20261213/design.csv) | All 2,640 R2-r2 combinations, with the original 1,440 included A/B cells marked |
| [Model and condition results](../../paper_experiments/thematic_manuscript_r4_20261213/summary.csv) | Content and fact F1, pooled fact precision, recall and F1, schema validity and usage |
| [Paired contrasts](../../paper_experiments/thematic_manuscript_r4_20261213/contrasts.csv) | Point estimates, document-level 95% bootstrap intervals and individual document effects |
| [Document results](../../paper_experiments/thematic_manuscript_r4_20261213/by_doc.csv) | Each document within model and condition |
| [Theme results](../../paper_experiments/thematic_manuscript_r4_20261213/by_theme.csv) | Each theme within model and condition |

Scores in summary tables are percentages. Validity is a count in summaries and a percentage-point change in contrasts. Blank fact scores are undefined for two empty objects. Timings omit unavailable batch latency recorded as zero. The timed column gives the number of usable latency observations. Fact P/R/F1 are computed from summed counts. The paired contrasts resample the ten documents jointly across conditions (20,000 draws, seed 20261213). The last ten columns report within-document means. The reported overall effect weights each defined pair equally, so it may differ from the unweighted mean of those columns.

## S2. Experimental inputs and preserved runs

[R2](../../paper_experiments/thematic_r2_20261210/README.md) denotes the second release of our thematic schemas. The suffix gives the revision number within that release. The initial R2 release covered four themes. [R2-r2](../../paper_experiments/thematic_r2_r2_20261211/CONTRACT.md) fixes the prompts and schemas for all eleven themes. The four unchanged schemas for *Identifiers*, *GHS Classification* and the two property themes retain their R2-r1 labels. [R2-r5](../../paper_experiments/thematic_r2_r5_scorer_v6_20261211/REPORT.md) identifies the corrected reference annotations used to score the saved responses. Section S3 documents the corrections and the separate versioning of the scoring rules.

The archive labels A–E identify stages of data collection. A, B and D are overlapping or complementary subsets of the final dataset (E). The earlier study (C) used different prompts and is reported only in the supplement. Section S4 below reconciles the response counts. See [the methods and study history](SDS_EXTRACTION_SUPPLEMENT.md#2-models-and-comparable-experimental-arms) for the subset definitions.

* The [eleven schemas](schemas_thematic_r2-r2/), [system templates](../../prompts/thematic/r2-r2/), [example sources](../../paper_experiments/thematic_dynamic_single_shot_20261211/README.md), [example manifest](demonstrations/manifest.json) and [references](../../ground_truth_thematic_r2-r5/) define panels A, B, D and E. Use only the ten manuscript editions. The reference directory also contains 21 development objects.
* Panel A includes [local text](../../paper_experiments/thematic_dynamic_single_shot_main_20261212/README.md), [local images](../../paper_experiments/thematic_gemma_overnight_20261212/e4b-images/README.md), [Sol text](../../paper_experiments/thematic_dynamic_single_shot_sol_batch_20261212/README.md) and [Sol images](../../paper_experiments/thematic_dynamic_single_shot_sol_images_20261212/README.md).
* Panel B uses the [seven-theme comparison](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/REPORT.md). Its E4B and Sol ZS controls are also included in A.
* Panel C uses [earlier four-theme generation records](../../paper_experiments/thematic_r2_r1_20261211/rescoring/20261211T072556.323534Z/cases.csv) and [R2-r1 rescoring](../../paper_experiments/thematic_r2_r1_20261211/REPORT.md). Only the four legacy arms on the common intersection enter C. Two Piryt image failures lead to two exclusions for every model. The extra Sol R2 arm and the earlier scores are outside the manuscript comparison.
* Panel D uses all 660 Gemma 4 31B R2-r2 responses. It combines the [220 archived text ZS and SS responses](../../paper_experiments/thematic_gemma_overnight_20261212/31b-text/README.md) with 440 additional responses. The [31B case ledger](../../paper_experiments/thematic_matrix_r4_20261213/gemma31b-results/cases.csv) gives scores, prompt and response hashes, token counts, runtime and the recorded session load. The [document scores](../../paper_experiments/thematic_matrix_r4_20261213/gemma31b-results/by_doc.csv) and [theme scores](../../paper_experiments/thematic_matrix_r4_20261213/gemma31b-results/by_theme.csv) give the detail behind the six conditions. The [offline replay](../../paper_experiments/thematic_matrix_r4_20261213/analyze_gemma31b.py) verifies the retained responses and recomputes R2-r5/v7 scores and paired intervals.

## S3. Reference and evaluation changes

The [four-theme mapping](../../paper_experiments/thematic_r2_r1_20261211/CONTRACT.md) and [eleven-theme specification](../../paper_experiments/thematic_r2_r2_20261211/CONTRACT.md) define scoring units and scope. Reviewing disagreements led us to check annotations against the printed SDSs. The R2-r2 prompts, schemas and archived responses remained fixed. The following counts compare each reference edition with its immediate predecessor. All 21 changes affected distinct evaluation objects. No second annotator independently verified the revisions.

| Reference edition | Objects changed | Examples checked against the source |
|---|---:|---|
| [R2-r3](../../paper_experiments/thematic_r2_r3_20261211/REPORT.md) | 9 | Rejoined a split Roth sentence on p. 5 and restored three separate Henkel handling instructions on p. 4. |
| [R2-r4](../../paper_experiments/thematic_r2_r4_scorer_v5_20261211/REPORT.md) | 10 | Removed the Phillips issue date and status from safety instructions on pp. 2–3 and restored five Roche combustion products across pp. 2–3. |
| [R2-r5](../../paper_experiments/thematic_r2_r5_scorer_v6_20261211/REPORT.md) | 2 | On p. 4 of each SDS, the Roth spill instructions belonged under a separate heading and the Piryt cross-reference pointed to Section 11. We moved both to `Other_Information` from `Cleaning_Up` and `Treatment`, respectively, preserving their text. |

For the subsequent R2-r6 revision, one author checked [29 identifier cases](../../paper_experiments/r425_release_20261217/identifier-review.csv) against the original SDSs, including transport numbers and supplier material numbers. The five-model comparison used R2-r5 throughout.

### Scorer v8 and its v7 baseline

The [v8 scorer](../../paper_experiments/thematic_r2_r5_scorer_v8_20261217/scorer.py) standardizes structural headings and selected unit spacing before applying the v7 comparison. See S15 for scope and exclusions. The [scorer](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/scorer.py) compares normalized predictions and R2-r5 references within the corresponding fields and counts matches, extractions without a match and missed reference units. Version 7 changed how the [normalization code](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/contract.py) derives context from headings. In v6 an explicit JSON null could conflict with a route stated in a heading. Version 7 treats a null value as an omitted key on both sides before deriving context, only for the following ten optional passage fields.

Audience, Conditions, Context, Effect_Type, Exposure_Route, Material, Protection_Detail, Rating_Dimension, Source_Headings and Spill_Size.

Required text, explicit qualifiers and literal strings such as “none” remain part of the comparison. Schema validation still uses the original response. The [replay report](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/REPORT.md) compares v6 and v7 with identical R2-r5 references. The [verification instructions](../../paper_experiments/thematic_r2_r5_scorer_v7_20261212/README.md) cover the 840 stored responses from study B.

### Coverage and migration checks

Table 1 of the manuscript identifies the evaluation editions. Each contributes eleven R2-r5 reference objects. The six empty objects all concern *German Storage Class*. The last column below counts individual text entries in five narrative themes during the earlier migration to R2-r2, including repeats. These counts describe the migration check and do not enter the calculation of fact F1.

| Evaluation SDS | Pages | Nonempty objects out of 11 | Narrative entries at migration |
| --- | ---: | ---: | ---: |
| Roth | 20 | 11 | 48 |
| Linde | 17 | 11 | 40 |
| Hach | 15 | 10 | 29 |
| Roche Diagnostics | 21 | 10 | 33 |
| Phillips 66 | 11 | 10 | 47 |
| Henkel | 13 | 11 | 46 |
| Akzo Nobel | 16 | 10 | 56 |
| Univar Solutions | 11 | 10 | 28 |
| Ricca | 9 | 10 | 16 |
| BASF | 15 | 11 | 31 |
| **Ten SDSs** | **148** | **104 of 110** | **374** |

The [migration ledger](../../paper_experiments/thematic_r2_r2_20261211/content_conservation.json) records the source and destination paths and counts by document, theme and field. The 50 evaluation objects accounted for 374 entries. Another 15 objects accounted for 217 entries across three additional documents (Abamectin 86, Dylon Dishwasher 52 and WATERBORNE 79). None of these three documents entered the ten-SDS comparison. We compared the text and its multiplicity within each field before and after migration. All 591 entries matched. The historical paths identify the original files in the development workspace. The release includes the ledger, which allows readers to check the counts. Preservation of existing annotations cannot establish their completeness or replace an independent review of the PDFs.

## S4. Five models under matched conditions

For [projected exact match by case](evidence/projected-em-cases.csv), `exact` is one when the complete v8 projections agree and zero otherwise. The denominator includes responses with undefined F1. The SHA-256 digest links each record to its stored response. [Table 5](evidence/panel-e-overview.csv) reports EM as a percentage of responses. The [theme data](evidence/panel-e-by-theme.csv) include counts and percentages. For Table 7, pool the defined case scores within each model and theme across all six conditions, weighting each case equally.

Panel E combines ten SDSs, eleven themes, two input modes, three prompts and five models. A condition consists of full PyMuPDF text or 150 dpi page images and one of three prompts (ZS, SS or ZS+CoT). SS uses a theme-specific example. The ledgers use `CoT` for ZS+CoT. Each condition contains 110 responses per model. All five models use R2-r2 prompts and R2-r5/v8 scoring. Each prompt fingerprint matches across models within a theme and strategy.

| Model | ZS | SS | ZS+CoT | Already in A, B or D | Added for E | Requested reasoning |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Gemini 4 Carbon | 220 | 220 | 220 | 280 | 380 | Low |
| GPT-6.2 Sol | 220 | 220 | 220 | 580 | 80 | Low |
| Gemma 4 31B | 220 | 220 | 220 | 660 | 0 | Low |
| Qwen4 35B A3B local | 220 | 220 | 220 | 0 | 660 | Low |
| Gemma 4 E4B | 220 | 220 | 220 | 580 | 80 | Low |
| Total | 1,100 | 1,100 | 1,100 | 2,100 | 1,200 | |

The 3,300 responses in E include the 280 shared A/B controls once. C uses 632 earlier responses. S6 adds 440 MLX responses and S7 adds 1,320 Qwen4 responses at None, 660 per deployment. S8 pairs the local None responses from S7 with the Low responses from E. Together these comparisons use 5,692 distinct retained responses. See the [Carbon](../../paper_experiments/thematic_matrix_r4_20261213/carbon-results/README.md), [Sol](../../paper_experiments/thematic_matrix_r4_20261213/sol-results/README.md) and [Qwen4 Low](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-reasoning-paired-20261216/README.md) run records. Sol's 80 additional responses for four themes used Batch, including a successful retry for Phillips *Identifiers* on images.

The [paired analysis](build_comparisons.py) verifies the archived inputs and builds the [case ledger](evidence/cases.csv) with the [source inventory](evidence/sources.json). In the [summary](evidence/summary.csv) and [contrasts](evidence/contrasts.csv), select scope 11 and the five models above. The local Low label is `Qwen4 lokal`. The [table generator](build_comparison_tables.py) verifies that the 2,100 earlier responses are present and writes the manuscript rows from unrounded results.

Each individual condition has 104 defined fact F1 pairs. Six empty *German Storage Class* cases have undefined F1. All 110 responses contribute to schema validity. We retain parsed objects with schema violations. All local Low responses parsed. The [per-SDS results](evidence/by_doc.csv), [per-theme results](evidence/by_theme.csv), [document omissions](evidence/document_effects.csv) and [theme differences](evidence/theme_effects.csv) give the underlying variation.

For each model the 15 pairs of conditions comprise six changes of prompt, three changes of input and six joint changes. Each interaction compares a prompt change on text with the same change on images, using the same SDS and theme across all four observations. Each model pair contributes six condition-specific differences, two input-specific averages and one overall average. Intervals are pointwise except for the simultaneous estimates in Tables S10–S12.

### Verify reference and output fact counts

In the [Table 5 data](evidence/panel-e-overview.csv), each of the 30 model–condition rows contains 110 responses. In each row, add true positives (`tp`) and false negatives (`fn`) to recover the same **1,527 reference facts**. To verify the output totals, use only the five rows with `input = All` and `prompt = All`. Sum `tp` and `fp` over those rows to count all predicted facts, including unmatched predictions. The `tp` column counts reference matches.

| Model | Matched (TP) | Unmatched output (FP) | Unmatched reference (FN) | Output fact instances (TP + FP) |
| --- | ---: | ---: | ---: | ---: |
| Gemini 4 Carbon | 8,618 | 1,740 | 544 | 10,358 |
| GPT-6.2 Sol | 8,405 | 2,328 | 757 | 10,733 |
| Gemma 4 31B | 7,713 | 1,979 | 1,449 | 9,692 |
| Qwen4 35B A3B Low | 7,570 | 2,450 | 1,592 | 10,020 |
| Gemma 4 E4B | 4,983 | 3,283 | 4,179 | 8,266 |
| Total | 37,289 | 11,780 | 8,521 | 49,069 |

The same sums can be reproduced from the [scorer v8 case ledger](evidence/cases.csv) in the proof archive. Select `Carbon`, `Sol`, `31B`, `Qwen4 lokal` and `E4B` in the `model` column. Group by `model`, `mode` and `strategy`. Sum `tp + fn` within any one group to get 1,527. Within each group, every `doc` and `theme` pair occurs once. Summing `tp + fp` over all 3,300 selected rows gives 49,069 output fact instances. Summing `tp` gives 37,289 reference matches. The same SDS facts recur across models and conditions.

### Error counts for the highest mean fact F1 in Table 5

Filter the [theme summaries](evidence/panel-e-by-theme.csv) to `model = Carbon`, `input = Images` and `prompt = ZS`. The 110 responses were all schema-valid. Of these, 53 matched exactly after projection, including six empty *German Storage Class* pairs. The mean fact F1 of 90.85% averages 104 defined case scores. The [exact matches](evidence/projected-em-cases.csv) and [case ledger](evidence/cases.csv) allow verification by SDS and theme.

| Theme | TP | FP | FN |
| --- | ---: | ---: | ---: |
| *Physicochemical Properties* | 224 | 151 | 49 |
| *Safety-Related Properties* | 117 | 58 | 8 |
| Both property themes | 341 | 209 | 57 |
| All eleven themes | 1,456 | 271 | 71 |

These are counts of matched and unmatched facts. A misplaced fact can contribute both an FP and an FN. The open lists have no defined true-negative count, so a false-positive rate cannot be calculated.

#### Why a property record can contribute several false positives

For the same Carbon run, 122 of 209 false positives occurred in output records that the scorer could not pair with a reference record. The remaining 87 included 31 conditions and 26 assessments. These counts describe the alignment and fields. They do not establish how many statements lacked support in the SDS.

| Theme | FP in unpaired output records | Other FP | Total FP |
| --- | ---: | ---: | ---: |
| *Physicochemical Properties* | 88 | 63 | 151 |
| *Safety-Related Properties* | 34 | 24 | 58 |
| Total | 122 | 87 | 209 |

On p. 5 of the Hach SDS, the steel corrosion rate is printed as 0.9144 mm/yr and 0.036 in/yr, the aluminium rate as 754.63 mm/yr and 29.71 in/yr. Carbon reported each metal and rate in a separate record under `Corrosion_of_Metals`. The [R2-r5 reference](../../ground_truth_thematic_r2-r5/Chlorine_EN_Hach/Safety_Related_Properties.json) combines the classification and both rates in one `Assessment`. The classification matched. Each unpaired record contributed one FP for `Material` and one for `Measurement` (value with unit). The two reference sentences describing the rates counted as FN. This accounts for eight of twelve FP and both FN in this response.

To reproduce the breakdown in a full checkout, select the 20 property rows for `Carbon`, `Images`, `ZS` in the [case ledger](evidence/cases.csv). Check each `source` against its `sha` and pass its `data` and the corresponding R2-r5 reference to [scorer v8](../../paper_experiments/thematic_r2_r5_scorer_v8_20261217/scorer.py) using `evaluate_fact_based`. Verify the three fact counts per case. Among FP details, count prediction paths containing `/extra:` for unpaired records. For the other FP, group by the final path element.

### Transfer from Gemma to local Qwen4

[Section 7 of the manuscript](R4-25.pdf#page=19) and p. S–10 of the supplement compare the three local models in E. Use the [theme summaries](evidence/by_theme.csv) for E4B, Qwen4 lokal and 31B. For each theme, count valid responses across all six conditions and average the defined case-level fact F1 scores. Each model has 60 responses per theme. For *German Storage Class*, six empty targets per condition leave 24 defined scores, with 60 for each other theme. These descriptive comparisons use the existing extraction instructions and do not estimate the effect of optimizing them for Qwen4.

### Page images versus native text

Table S9 and [Section 7](R4-25.pdf#page=20) compare full-page images at 150 dpi with the native PyMuPDF text from the same PDF. The [table rows](data/r4-five-modality.tex) and [full ledger with document estimates](evidence/modality.csv) use images minus text. Pair on document, theme, model and prompt. Average over the three prompts for each model, over the five models for each prompt and over all fifteen combinations for the overall comparison. The API deployment of Qwen4 and the MLX ablation remain separate. Of 1,650 matched pairs of requests, there are 1,560 defined F1 pairs across 104 targets. Schema validity uses all 110 targets. The bootstrap resamples whole documents jointly across the fixed models, modes and prompts.

For the descriptive comparison in Section 6.2 and [Table S9, panel B](data/r4-five-modality-counts.tex), use the [case ledger](evidence/cases.csv) for Carbon, Sol, 31B, Qwen4 lokal and E4B. Compute each fact F1 as 100 × 2TP / (2TP + FP + FN) and omit pairs with an undefined score. For each of the 1,560 pairs, subtract the text score from the image score before rounding. The difference was positive for 441 pairs, negative for 393 and zero for 726. Each model contributes 312 pairs (104 targets × 3 prompts). Row percentages and mean absolute differences include ties. The mean of the absolute differences was 8.98 percentage points. The signed mean was +0.08 points. Equal scores need not indicate identical extractions.

| Setting | Fact F1 change [95% interval] | Content F1 change [95% interval] | Schema validity change [95% interval] |
| --- | ---: | ---: | ---: |
| All models and prompts | +0.08 [−1.49, 1.59] | +0.57 [−0.75, 1.82] | −0.18 [−1.09, 0.79] |
| ZS | −0.12 [−2.46, 2.20] | +0.41 [−1.56, 2.17] | −1.64 [−3.64, 0.36] |
| SS | +0.14 [−1.49, 1.83] | +1.55 [0.23, 2.76] | +0.00 [−2.36, 2.36] |
| ZS+CoT | +0.21 [−1.32, 1.72] | −0.27 [−2.04, 1.61] | +1.09 [−0.55, 2.55] |
| Carbon | +1.37 [0.79, 2.00] | +1.60 [0.91, 2.35] | +0.00 [0.00, 0.00] |
| Sol | +0.26 [−1.37, 1.63] | +0.61 [−1.17, 2.05] | −0.30 [−0.91, 0.00] |
| 31B | −0.29 [−2.18, 1.56] | −0.06 [−1.75, 1.73] | +0.00 [−0.91, 0.91] |
| Qwen4 | +1.46 [−1.23, 4.52] | +2.65 [−0.33, 5.92] | +0.91 [−0.61, 2.73] |
| E4B | −2.42 [−7.21, 2.23] | −1.97 [−6.53, 2.66] | −1.52 [−5.45, 2.73] |

The next table compares changes in mean fact F1 directly. Each row subtracts the second image-minus-text change from the first within each matched target. Model comparisons average over prompts and prompt comparisons average over models. The intervals below are pointwise across 20,000 document resamples. Table S11 reports the simultaneous intervals and adjusted p-values for the ten model pairs.

| Comparison | Difference in image effects (pp) [95% interval] |
| --- | ---: |
| Carbon minus Sol | +1.11 [−0.46, 3.15] |
| Carbon minus 31B | +1.66 [−0.21, 3.44] |
| Carbon minus Qwen4 | −0.09 [−2.84, 2.46] |
| Carbon minus E4B | +3.79 [−0.47, 8.19] |
| Sol minus 31B | +0.54 [−1.50, 2.69] |
| Sol minus Qwen4 | −1.20 [−5.63, 2.51] |
| Sol minus E4B | +2.67 [−2.68, 7.79] |
| 31B minus Qwen4 | −1.74 [−5.17, 1.33] |
| 31B minus E4B | +2.13 [−1.92, 6.11] |
| Qwen4 minus E4B | +3.87 [−0.51, 7.93] |
| ZS minus SS | −0.27 [−1.98, 1.91] |
| ZS minus ZS+CoT | −0.33 [−2.27, 1.65] |
| SS minus ZS+CoT | −0.06 [−1.61, 1.45] |

The ledger stores percentages in the text and image columns and percentage-point differences in the remaining score columns. For direct comparisons of changes, the two absolute score columns are empty. The ten document columns give within-SDS differences. The overall estimates weight each defined document–theme target equally and can differ from an unweighted average of the ten columns. Displayed scores are rounded only after differencing.

### Prompt effects across models

Table S8 and [Section 7](R4-25.pdf#page=19) use the same five models and 104 defined document–theme targets as Panel E. For each target, the [table generator](build_comparison_tables.py) subtracts the ZS fact F1 score from the SS or ZS+CoT score within each model and mode. It then averages these changes with equal weights for the five models and, for the combined rows, both input modes. Each of the 20,000 document resamples keeps all models and modes together. The number of source documents remains ten.

The middle block of [Table S8](data/r4-five-prompt-effects.tex) compares paired changes directly. For text SS minus ZS, the local Qwen4 change minus the Carbon change was +7.87 points [4.98, 11.12]. We selected these extremes after inspecting the model results. For Sol, the ZS+CoT minus ZS change on text minus the change on images was +2.40 points [0.38, 4.72], also reported in Table S6. These pointwise intervals describe sensitivity to document composition for the tested deployments and fixed demonstrations. The number of demonstrations did not vary within SS.

<a id="single-shot-effects-by-model-group-on-text"></a>

### SS effects by model group on text

Section 6.5 and the last block of Table S8 report an exploratory comparison selected after examining the model results. For each of 104 defined text targets, we calculated SS minus ZS in fact F1 and averaged these differences within each group. Each open-weight model (31B, local Qwen4 Low, E4B) received weight 1/3 and each commercial model (Carbon, Sol) weight 1/2. We subtracted the mean for commercial models from the mean for open-weight models within each target and averaged across targets. The [group ledger](evidence/text_ss_groups.csv) gives the unrounded estimates, pointwise intervals and ten within-document means.

We sampled ten whole SDSs with replacement in each of 20,000 draws (NumPy default generator, seed 20261213). We kept models, prompts and themes paired and weighted each target by its SDS multiplicity. The 2.5th and 97.5th percentiles of the contrasts give the 95% interval. The group means were +2.45 and −1.86 points. Their difference before rounding was +4.31 [2.10, 6.66] points. Nine SDSs had a positive difference and Roche had −1.53 points. The interval is unadjusted for selection and multiple comparisons. The five deployments were fixed, so the estimate cannot establish a model-size effect or generalize to other models.

<a id="simultaneous-intervals-for-the-text-single-shot-effect"></a>

### Simultaneous intervals for the SS effect on text

Table S10 covers all ten unordered pairs of the five Panel E deployments, including local Qwen4. The outcome is mean case fact F1 on native text. For each of 104 defined document–theme targets, subtract ZS from SS in each model. Then subtract the second model's change from the first. A positive estimate means that the first model gained more or lost less. The [ledger](evidence/text_ss_pairs.csv) gives the two mean changes, their difference, pointwise and simultaneous limits, bootstrap standard deviations, adjusted p-values and all ten document means. The [table generator](build_comparison_tables.py) supplies the underlying estimates for the [proof rows](data/adjusted-text_ss.tex) from the unrounded scores.

1. For each contrast j, calculate the observed mean difference D(j). Resample the ten SDSs jointly for all ten pairs with the Section 5.3 weights (20,000 draws, seed 20261213). Within a draw, weight every defined target by its SDS multiplicity. Call the resulting mean Dboot(b,j).
2. Let s(j) be the sample standard deviation of Dboot(b,j) across draws (divisor 19,999). Use this same scale for each draw. For draw b take the maximum across the ten contrasts of the absolute value of (Dboot(b,j) − D(j)) / s(j). Call this maximum M(b).
3. The 95th percentile of M is 2.616417 with linear interpolation. The approximate simultaneous 95% limits are D(j) ± 2.616417 × s(j), computed with the unrounded multiplier. The pointwise columns retain the original 2.5th and 97.5th percentiles of Dboot(b,j).
4. The two-sided adjusted p-value for zero difference is (1 + the number of draws with M(b) at least as large as the absolute value of D(j) / s(j)) divided by 20,001. For Qwen4 minus Carbon, zero draws met that criterion, giving 1/20,001 (less than 0.0001). The simultaneous interval was [3.69, 12.04] percentage points.

Four simultaneous intervals exclude zero, compared with five pointwise intervals. This single-step adjustment targets family-wise error within the ten text comparisons only. We selected the comparison family after inspecting results. The procedure does not account for that choice, comparisons on other outcomes, input modes or prompts, generation variability or annotation uncertainty. Ten document clusters limit the accuracy of the bootstrap approximation.

### Simultaneous intervals for the effect of page images

Table S11 compares all ten pairs of the five Panel E deployments on mean case fact F1. For each of 104 defined document–theme targets, subtract text from images within each prompt and average the three changes with equal weights. Subtract the second model's average from the first. Each model contributes 312 defined image–text pairs. The [modality ledger](evidence/modality.csv) also gives the pointwise results.

The [table generator](build_comparison_tables.py) applies the maximum absolute standardized deviation procedure above to these ten model contrasts as a separate family. The 20,000 draws retain all prompts and models for each resampled document. The 95th percentile of the ten-contrast maximum is 2.593085. The [full ledger](evidence/modality_pairs.csv) records the estimates, per-document differences, standard deviations, unrounded multiplier, interval limits and exceedance counts for the [proof rows](data/adjusted-modality.tex).

All ten pointwise and simultaneous intervals cover zero. Qwen4 minus E4B was +3.87 points, with a pointwise interval of [-0.51, 7.93] and a simultaneous interval of [-1.73, 9.48]. Its adjusted two-sided p-value was 0.2996.

<a id="simultaneous-intervals-for-the-effect-of-stepwise-checking"></a>

### Simultaneous intervals for the ZS+CoT effect

Table S12 compares the change in mean case fact F1 when switching from ZS to ZS+CoT. We hold the deployment's reasoning setting fixed. Each model contributes 208 defined ZS+CoT versus ZS pairs, with 104 in each input mode. Within each SDS and theme, we compute the two changes separately and average them with equal weights. We subtract the second model's average from the first for each of the 104 common targets. This comparison uses ten documents and excludes the API variant of Qwen4 and the separate MLX reasoning ablation.

| Model | Text (pp) | Images (pp) | Both modes (pp) |
| --- | ---: | ---: | ---: |
| Carbon | +0.70 | −0.70 | 0.00 |
| Sol | +1.66 | −0.74 | +0.46 |
| 31B | +0.16 | −0.30 | −0.07 |
| Qwen4 local | +0.52 | +5.93 | +3.22 |
| E4B | −2.58 | −2.06 | −2.32 |

The input-specific estimates also appear in Table S6. We calculated the averages and differences from unrounded scores. The [table generator](build_comparison_tables.py) applies the maximum absolute standardized deviation procedure above to the ten model pairs as a separate family. The 95th percentile of the 20,000 maxima is 2.632446. The [paired ledger](evidence/cot_pairs.csv) records both mean changes, the ten document differences, standard deviations, pointwise and simultaneous limits and adjusted p-values for the [proof rows](data/adjusted-cot.tex).

Four pointwise and three simultaneous intervals excluded zero. The simultaneous intervals favoured Qwen4 over Carbon, Sol and E4B. Qwen4 minus E4B was +5.54 points, with a pointwise interval of [2.89, 8.40] and a simultaneous interval of [1.82, 9.27]. Its adjusted two-sided p-value was 0.0012.

The three families in Tables S10–S12 were selected after inspecting results. Each adjustment targets family-wise error within its own ten pairs. There is no joint correction over all three families or over other analyses. Individual model effects, comparisons between prompts averaged across models, content F1 and validity results retain pointwise intervals.

## S5. Prototype and method selection

The [methodological supplement](SDS_EXTRACTION_SUPPLEMENT.md) gives the pilot conditions, case counts, observed scores, decision criteria and links to the underlying comparisons for manuscript Sections 3–6. The [Nemotron pilot](SDS_EXTRACTION_SUPPLEMENT.md#development-pilot-with-nvidia-nemotron-3-nano-omni) reports API failures separately from field accuracy and explains the exclusion from the main study.

The [Qwen 3.8 27B pilot](SDS_EXTRACTION_SUPPLEMENT.md#reasoning-settings-in-the-qwen-38-27b-pilot) documents apparent reasoning loops at the reported default (`xhigh`) and the subsequent comparison of `none`, `low` and `medium` on 22 shared cases. The early records do not identify the effective reasoning setting.

## S6. E4B MLX reasoning ablation

The following archive links refer to the v7 analysis. Current estimates are in the [v8 ledger](evidence/ancillary.csv). The [ablation report](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/results/README.md) compares `none` and `low` on one E4B MLX 4-bit deployment. It covers ten SDSs, eleven themes and both input modes with the R2-r2 ZS prompts. All 440 responses were scored with R2-r5 references and v7. The [case ledger](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/results/cases.csv), [paired contrasts](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/results/contrasts.csv), [per-document scores](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/results/by_doc.csv) and [per-theme scores](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/results/by_theme.csv) describe the comparisons separately for PyMuPDF and images. The [offline replay](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/evaluate_completed.py) retains the original v7 outputs and reproduces the [sensitivity analysis](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/results/sensitivity.csv) for the one Linde image pair with a varying reference-fact count. The [source inventory](../../paper_experiments/thematic_e4b_mlx_reasoning_20261215/results/sources.json) binds the retained responses by SHA-256.


## S7. Qwen4 35B A3B deployment comparison

We first used Qwen4 in the main evaluation after fixing the prompts and schemas developed with Gemma on Abamectin and WD-40. This initial comparison informed the choice of local deployment. Both deployments here used reasoning None. Panel E uses local Qwen4 Low (S8). The [local run](../../paper_experiments/thematic_matrix_r4_20261213/QWEN4_LOCAL.md) used Unsloth GGUF Q4_K_S via llama.cpp in LM Studio with a closed empty thinking block as assistant prefill. The [API run](../../paper_experiments/thematic_matrix_r4_20261213/QWEN4.md) used OpenRouter model `qwen/qwen4-35b-a3b`. All retained requests used Darkbloom with INT4 listed in the [endpoint metadata](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-endpoints.json). Both deployments used the same system and user messages, temperature zero, seed 42, a 32,768-token output limit and a request for no internal reasoning. The ZS+CoT prompt still explicitly asked for stepwise checking. The two configurations differ in quantization, serving software and assistant prefill. Their difference cannot isolate the effect of hosting.

Before the local run, a technical check on Roth acetone (*German Storage Class*, image ZS) reported 129 reasoning tokens despite the request for none. We excluded this response. Two synthetic checks with the empty thinking block reported zero reasoning tokens. We kept the extraction prompts and schemas fixed.

One interrupted API answer for Univar *Identifiers* under text SS was replaced by a completed retry. We retained one answer per condition and target. The following differences use **API minus local** throughout. The [original run report](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-results-660/README.md) uses the reverse direction. F1 scores are percentages. Brackets give pointwise 95% intervals from 20,000 paired document resamples with seed 20261213.

| Input and prompt | Defined pairs | Local fact F1 | API fact F1 | Difference (pp) [95% interval] | Valid local | Valid API |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Text ZS | 104 | 75.72 | 79.08 | +3.36 [-1.54,7.88] | 106 | 107 |
| Text SS | 104 | 81.02 | 83.60 | +2.58 [-0.69,5.83] | 105 | 107 |
| Text ZS+CoT | 104 | 77.30 | 78.57 | +1.28 [-4.03,5.77] | 101 | 104 |
| Images ZS | 104 | 78.04 | 80.04 | +2.00 [-5.34,8.23] | 102 | 109 |
| Images SS | 104 | 82.03 | 80.33 | -1.70 [-7.79,3.81] | 106 | 107 |
| Images ZS+CoT | 104 | 78.28 | 78.95 | +0.67 [-6.50,6.81] | 101 | 107 |
| Text, all prompts | 312 | 78.01 | 80.42 | +2.41 [-0.72,5.23] | 312 | 318 |
| Images, all prompts | 312 | 79.45 | 79.77 | +0.32 [-6.39,6.02] | 309 | 323 |
| All conditions | 624 | 78.73 | 80.09 | +1.36 [-3.22,5.47] | 621 | 641 |

Although all six condition-specific intervals for mean fact F1 include zero, the data do not establish equivalence. Of 624 defined pairs, the API scored higher on 223, tied on 263 and scored lower on 138. Content F1 averaged 65.34% locally and 67.99% via API (difference +2.65, -1.46 to 6.55). Pooled fact F1 was 75.24% and 77.95%, respectively.

SS gave the highest observed mean fact F1 in both modes for both deployments. With text, SS minus ZS was +5.30 points locally (1.22 to 8.83) and +4.52 via API (0.83 to 8.45). With images these differences were +3.98 (-0.69 to 8.30) and +0.29 (-1.71 to 2.14). The text gain minus the image gain was +1.32 (-1.89 to 4.71) locally and +4.23 (0.13 to 8.73) via API. The overall 31B advantage was +4.70 (2.56 to 6.56) against local Qwen4 None and +3.33 (0.0002 to 7.29) against the API deployment.

The following archive links refer to the v7 analysis. Current estimates are in the [v8 ledger](evidence/ancillary.csv). The [matched case records](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-results-660/cases.csv), [request receipts](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-results-660/receipts.csv) and [paired estimates](../../paper_experiments/thematic_paired_20261215/contrasts.csv) support this comparison. The [tables for all six deployments](../../paper_experiments/thematic_paired_20261215/README.md) give the corresponding comparisons with each other deployment for every prompt and input mode.

## S8. Local Qwen4 reasoning ablation

All 660 local pairs match on SDS, theme, input mode and prompt. The underlying R2-r2 system and user content is identical within each pair. The None arm used the closed empty thinking prefill. The Low arm used a verified load-time template without that prefill. Both used the same quantized model, context, sampling settings and output limit. The comparison estimates the change between these two configurations. Both arms use scorer v8 with R2-r5 references. The 95% intervals are pointwise across 20,000 paired document resamples.

| Input | Fact F1 None → Low (%) | Fact delta (pp) [95% interval] | Projected EM None → Low | EM delta (pp) [95% interval] |
| --- | ---: | ---: | ---: | ---: |
| Text | 78.01 → 81.27 | +3.26 [-1.19,7.76] | 56/330 → 78/330 | +6.67 [3.64,10.00] |
| Images | 79.45 → 82.73 | +3.28 [-0.44,6.79] | 74/330 → 87/330 | +3.94 [-0.30,7.88] |
| Both | 78.73 → 82.00 | +3.27 [-0.41,6.67] | 130/660 → 165/660 | +5.30 [2.42,8.48] |

The following archive links refer to the v7 analysis. Current estimates are in the [v8 ledger](evidence/ancillary.csv). Fact F1 uses 312 defined pairs per input. The [paired report](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-reasoning-paired-20261216/README.md) gives the per-prompt and per-SDS results, pooled fact F1, populated-only EM, validity and latency. The [case ledger](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-reasoning-paired-20261216/cases.csv), [contrast ledger](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-reasoning-paired-20261216/contrasts.csv) and [source inventory](../../paper_experiments/thematic_matrix_r4_20261213/qwen4-reasoning-paired-20261216/sources.json) trace the comparison to retained responses.

## S9. Language and numbered subsections

Section 6.3 of the paper reports two exploratory comparisons of mean fact F1 across the ten SDSs in Table 1. [Section 7](R4-25.pdf#page=20) explains why language, numbering, product and supplier differences cannot be separated reliably. The unit of analysis is one SDS. The authors classified printed decimal headings such as 2.1 as numbered subsections.

Run `python -B build_document_groups.py` from this directory. The [script](build_document_groups.py) joins the [case scores](evidence/cases.csv) to the [projected exact matches](evidence/projected-em-cases.csv) by case key, checks response digests and verifies the overall results against [Table 5](evidence/panel-e-overview.csv). The analysis includes the five models and all six conditions in the main study.

- Table S16 gives differences between equally weighted SDS means. The [permutation results](evidence/document_contrasts.csv) include counts of assignments at least as extreme as observed, total assignments, exact two-sided probabilities and Holm-adjusted probabilities. The two fact F1 tests form one family. The six other tests form a second family.
- Table S17 repeats the fact F1 comparisons within overlapping groups, without *German Storage Class* and with equal weight per defined document–theme pair. These checks use unadjusted probabilities.
- Table S18 gives the [ten document means](evidence/documents.csv). The column `fact_common` excludes *German Storage Class*. All four SDSs with defined scores for this theme had numbered subsections.

### S9.1 Language and numbering by model

Run `python -B build_model_groups.py` after the document analysis above. This [script](build_model_groups.py) reads the same cases, verifies the document scores against [by_doc.csv](evidence/by_doc.csv) and checks that the five model means reproduce the group means in Tables S16 and S17. The [full results](evidence/model_contrasts.csv) include both group means, group sizes, differences in percentage points, counts of extreme and total assignments, exact two-sided probabilities and Holm-adjusted probabilities.

Table S19 compares German with English SDSs and SDSs with numbered subsections with those without. Each SDS receives equal weight. The ten model-specific fact F1 tests form a single Holm family. The first threshold of 0.005 at a familywise level of 0.05 is below the bounds of 1/45 for language and 2/252 for numbering. Table S20 reports the [per-document results](evidence/model_documents.csv) for each model. [Section 7 of the manuscript](R4-25.pdf#page=20) discusses the observed Carbon difference.

### S9.2 Other measures and sensitivity checks by model

Table S21 covers the 30 secondary tests of content F1, projected EM and schema validity. Table S22 covers the 30 sensitivity checks, including the rows marked as case-weighted in the CSV. Holm adjustment applies separately within each table. The restricted tests enumerate ten language assignments within numbered SDSs and 56 numbering assignments within English SDSs. No test establishes equivalence or tests an interaction between model and document group.

## S10. Token counts and response parsing

### S10.1 Maximum token counts by input and prompt

Table S23 and Section 6.2 of the manuscript use the 3,300 main-study responses listed in the [case ledger](evidence/cases.csv). Within each of the six input–prompt groups, take the maximum reported input count over all five models. For the maximum total, add each response's input and completion counts before taking the maximum. Completion includes reported reasoning. Each column can select a different response.

| Input | Prompt | Maximum input tokens | Maximum total tokens |
| --- | --- | ---: | ---: |
| PyMuPDF text | ZS | 17,022 (31B and E4B) | 36,882 (Qwen4 Low) |
| PyMuPDF text | SS | 17,408 (31B and E4B) | 26,337 (Qwen4 Low) |
| PyMuPDF text | ZS+CoT | 17,064 (31B and E4B) | 35,640 (Qwen4 Low) |
| Page images | ZS | 56,788 (Sol) | 58,013 (Sol) |
| Page images | SS | 57,129 (Sol) | 58,371 (Sol) |
| Page images | ZS+CoT | 56,829 (Sol) | 58,054 (Sol) |

The second panel of Table S23 gives maxima across the 660 requests for each model. Remaining context is the recorded context setting minus the maximum input and the full 32,768-token completion allowance. The context setting was requested at 131,072 for both Gemma models and verified at 132,096 for local Qwen4 Low.

| Model | Maximum input | Maximum completion | Maximum total | Local context setting | Remaining with full reserve |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Carbon | 26,467 | 18,003 | 33,119 | — | — |
| GPT-6.2 Sol | 57,129 | 1,428 | 58,371 | — | — |
| Gemma 4 31B | 23,725 | 8,812 | 30,435 | 131,072 | 74,579 |
| Qwen4 Low | 48,570 | 24,168 | 50,934 | 132,096 | 50,758 |
| Gemma 4 E4B | 23,725 | 7,840 | 26,032 | 131,072 | 74,579 |

In a full project checkout, select the five main-study models in `evidence/cases.csv`, then open each row's `source` and verify its `sha`. Use `prompt_tokens` and `completion_tokens` from the saved responses. Qwen4 Low receipts store these under `response.usage`. For the first panel, group by `mode` and `strategy`, where `CoT` corresponds to ZS+CoT. For the second, group by `model`. The largest total comes from the [Roche *Physicochemical Properties* request to Sol](../../real_runs/thematic-dynamic-single-shot-sol-images-20261212/raw/gpt-6.2-sol/few-shot/multi_modal_Physical_Chemical_Properties_gpt-6.2-sol_few-shot_SDS_EthanolBio_EN_Roche_r2-r2-97fef02d_examples-cd81f61e_system-v1.json).

### S10.2 Automatic JSON repair in four E4B responses

The [case ledger](evidence/cases.csv) identifies each archived response by its source path and full SHA-256 digest. The prefixes below are unique in the ledger. Line numbers refer to the first JSON decoding error after stripping the Markdown fences and surrounding whitespace.

| SDS and theme | Input and prompt | SHA-256 prefix | Line | Result after repair |
|---|---|---|---:|---|
| Roth, *Handling and Storage* | Text SS | `d2f4196ed1d5` | 50 | The ventilation text list closed correctly. An empty `Safe_Handling` list remained invalid. |
| Ricca, *First Aid Measures* | Text SS | `3c67bc819b6a` | 93 | The parser closed the `Treatment` list. Three other lists remained empty and invalid. |
| Ricca, *Personal Protection Measures* | Text SS | `5d95b4d03cc8` | 40 | The parser closed the glove text list under `Skin_and_Body_Protection`. The object passed validation. |
| Phillips, *First Aid Measures* | Images ZS | `8a09a130a705` | 53 | The parser recovered the heading list but placed `Symptoms` inside the first `General_Information` record. The record lacked `Text` and contained an unexpected key. |

In a full checkout, verify each file against the ledger digest and pass its `raw_response` to [parse_json_response](../../src/sds_workflow.py). For all four cases, standard JSON decoding failed both after fence removal and on the substring from the first opening brace to the last closing brace. The fallback `json_repair.repair_json(..., return_objects=True)` reproduced the stored `data` objects with version 0.64.4. The ordered sequences of quoted keys and values matched the original responses. Validation against the [generation schemas](schemas_thematic_r2-r2/) reproduced the archived errors. All four responses were scored without manual edits.

## S11. Source position and extraction quality

Run `python -B build_position.py` with Python 3.10 or later and NumPy from this directory. The [script](build_position.py) rebuilds the seven table inputs for S11 and five for S13 offline. No model calls or supplier PDFs are needed.

- **Tables S24–S25.** The [case scores](evidence/cases.csv) use the five main-study configurations, including Qwen4 Low. Join by SDS, input mode and the section assigned to each theme in Table S25. The [160 section intervals](evidence/position_anchors.csv) cover eight distinct sections per SDS and mode. Positions are fractions of the SDS. The first third ends just before 1/3 and the middle third just before 2/3. The [group summaries](evidence/position_groups.csv) include both the start and the midpoint. Scores equal to a cutoff are excluded from the count below it.
- **Table S26.** The [adjusted estimates](evidence/position_adjusted.csv) give the full fit (empty omitted field) and each single-SDS omission. Both position indicators and outcomes are centred separately within each input mode. These contrasts describe the available section positions only.
- **Table S27.** The [pilot ledger](evidence/position_pilot.csv) records two evaluations of the same 36 requests. For each parser, match section and repetition across all three placements and require eligibility at every placement. Multiply archived F1 fractions by 100. Compute differences before rounding. Repetition indices 0–2 correspond to seeds 42–44. The context was 132,096 tokens with a 16,384-token output limit. The earlier `anchored-reference-facts-v2` scores are separate from v7.
- **Tables S28–S30.** The [model groups](evidence/position_model_groups.csv) give counts, percentages and means for each third by model, including results by SDS and input mode and a check excluding Section 9. The [model estimates](evidence/position_model_adjusted.csv) contain 110 fits across five models, two position measures and eleven samples (all ten SDSs or one omission). Within each model the three prompts contribute equally to each of the 200 SDS, theme and input combinations. The script checks that averaging the model estimates recovers the pooled coefficients for every outcome, position measure and omission. The full project also provides an [independent least-squares fit](../../paper_experiments/r4_position_screen_20261216/by_model.py).

In the full project, [the position script](../../paper_experiments/r4_position_screen_20261216/analyze.py) verifies the source hashes against the document manifest. The [edition list](../../paper_experiments/r425_release_20261217/editions.csv) preserves the ten relevant records. It locates headings 1–10 on their recorded pages and uses the next heading in each representation's order. In the Phillips SDS the text order of headings 3 and 4 differs from the page order. The [original](../../paper_experiments/fact_policy_v2_context_20261130/evaluations/original/runs.csv) and [recovered](../../paper_experiments/fact_policy_v2_context_20261130/evaluations/recovered/runs.csv) pilot ledgers supply the rows with `suite=position`. Recomputing the anchors requires the source PDFs.

## S12. Source audit of property false positives

[Supplement S12](Supplement-R4-25.pdf#page=22) covers all 969 false positives in the two property themes with ZS on page images (20 responses per model). Table S31 retains the original Carbon analysis. [Table S32 and Figure S2](Supplement-R4-25.pdf#page=23) compare the five models. [Tables S33 and S34](Supplement-R4-25.pdf#page=24) break the counts down by document and theme. The denominator for each category percentage in Figure S2 is the number of false positives for that model. Counts describe scored units, not distinct model decisions.

The [ledger](evidence/property-fp-audit.csv) identifies each scored unit, prediction path, source page or pages, category and reason. PDF page numbers start at one. Use the complete corresponding record when reviewing a fragment. A method abbreviation, for example, can produce two separate units. The response, R2-r5 reference and PDF hashes identify the reviewed files.

The prompt covered the full SDS. For each unit, first check for content with no source anywhere in that document. No unit met that narrow definition. Flag a questionable assignment before considering representation or additional content. Count a representation difference when the corresponding reference already expresses the same information for that property and material, including combined text, units or notation. Count additional content for explicit details or further occurrences beyond the corresponding reference. A condition repeated with each of two printed units may be part of a representation difference if the reference gives it once for that same measurement. A condition absent from the reference but stated in a section-wide note is additional content. An ambiguous change of property takes precedence over either.

The audit uses the archived answers, including schema failures. The model names match the case ledger. Qwen4 lokal is the local Low deployment. Its archived receipts use the parsing and normalisation procedure in [build_results.py](build_results.py). Carbon IDs 1–209 are unchanged. IDs 210–969 cover the other four models. The source pages identify the evidence for the content, including possible origins of a misplaced qualifier. Page evidence cannot show how a model arrived at its answer.

**Scope and content.** The unsupported category requires content with no identifiable source anywhere in the SDS. Incorrect recombinations of identifiable values, units and status labels count as questionable scope. Ambiguous assignments are included there too. A missing reagent identity is a scope concern, while a correct identity retained in another field of the same record can be a representation difference. A printed heading copied into a note is additional content. Treating the heading as a test method is a scope concern. The material and its associated facts are evaluated in context. Identical normalised strings need not have the same classification across models.

For example, Qwen4 retained the two Roche reagent labels in a different field (IDs 452–515). Sol repeated the default conditions of the Phillips SDS (e.g. 568–570). On Henkel, 31B emitted the density unit in a list (642). E4B assigned the unit of a different density measurement to the Piryt relative density (783). The latter is a wrong result despite both elements being present in the source.

**Carbon alignment.** The [record alignment counts](#why-a-property-record-can-contribute-several-false-positives) and the source audit answer different questions.

| Scorer v8 result | Representation | Additional or repeated | Questionable scope | Unsupported content | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| FP in unpaired output records | 33 | 63 | 26 | 0 | 122 |
| Other FP | 59 | 26 | 2 | 0 | 87 |
| All property FP | 92 | 89 | 28 | 0 | 209 |

Examples include Hach corrosion rates (IDs 67–74), Piryt component rows (156–170) and the assignment of a general status to two specific Linde limits (42–45). The latter illustrates why an invented value and an incorrect association need separate checks. The 28 Carbon cases include ambiguous assignments. They cannot all be treated as confirmed errors. The review was performed by OpenAI Codex without independent expert adjudication. It cannot establish a hallucination rate for the pipeline.

Run the [audit check](check_property_audit.py) from the manuscript directory. The first command checks the counts of all 100 cases, every row of Tables S31–S34 and the Figure S2 inputs using the proof files. The second requires a full project checkout, including the original PDFs, and replays v8 against the saved outputs. Both checks are offline. Neither independently validates the semantic judgements.

```sh
python -B check_property_audit.py
python -B check_property_audit.py --project ../..
```

## S13. Source position by model, input mode and prompt

Run `python -B build_position.py` from this directory. The [comparison module](position_conditions.py) applies the [per-model calculations](position_31b.py) to the five models in S11 and checks the fits against the model estimates there. The 3,000 cases cover the same 100 targets in each of 30 conditions. The ledgers use `CoT` for ZS+CoT and `Qwen4 lokal` for local Qwen4 Low. The All rows combine the three prompts. The separate Abamectin pilot is excluded.

- [Table S35 data](evidence/all_position_groups.csv) give per-document and overall counts, shares below the two exploratory cutoffs, mean fact F1 and mean fact recall by third. An empty document field selects the full sample. Empty thirds have no defined percentages.
- [Table S36 estimates](evidence/all_position_adjusted.csv) give the middle-minus-first coefficient for each model, input and prompt. Regressions include SDS and theme indicators. The position indicator is one for the middle third. Joint fits allow separate effects by input mode with a shared position coefficient. The indicator formulation accommodates incomplete target grids in the sensitivity checks.
- [Input gaps](evidence/all_position_images_minus_text.csv) subtract the text coefficient from the image coefficient before rounding. A positive gap means the middle-minus-first difference is more positive for images. This comparison alone cannot establish an overall advantage of page images.
- For Table S37, average the [unrounded differences](evidence/all_position_comparison.csv) across the five models with equal weights for each prompt and position definition. The gap for the All row also gives each prompt equal weight within each model.
- Table S38 uses the range over ten nonempty omission fields with `selection=all` and section midpoints. Separately, use `selection=same_third` with no omission for the 95 matched targets. Table S39 applies the same checks to SS gaps and includes section starts, which retain 94 matched targets. The two subsets differ. The omission ranges are descriptive. No hypothesis tests were performed for this exploratory breakdown.

In the full project, the [archived analysis](../../paper_experiments/r4_position_screen_20261216/by_input_prompt_all.py) checks scores against the case ledger. The original 31B CSVs and LaTeX rows remain available for comparison with the earlier proof. The build reproduces both sets of results without supplier PDFs or model calls.

<a id="s14-single-shot-system-prompt-for-identifiers"></a>

## S14. SS system prompt for Identifiers

The [complete system prompt](demonstrations/identifiers-system-prompt.txt) is the exact UTF-8 text used for SS extraction of Identifiers. [Pages S–28 and S–29](Supplement-R4-25.pdf#page=28) show the opening instruction and [JSON schema](schemas_thematic_r2-r2/Identifiers.json). [Page S–30](Supplement-R4-25.pdf#page=30) contains the shared and theme-specific extraction instructions. [Page S–31](Supplement-R4-25.pdf#page=31) shows the demonstration and final instruction. For exact line breaks and indentation, use the text file.

The [verbatim demonstration](demonstrations/identifiers-single-shot.txt) begins at `# Demonstration` and ends with the instruction to return JSON for the target SDS. The [prompt builder](../../paper_experiments/thematic_dynamic_single_shot_20261211/run.py) appends this block to the ZS system prompt after two newline characters. The [example source and annotation](../../paper_experiments/thematic_dynamic_single_shot_20261211/examples/Identifiers.json) refer to the PanReac acetic acid SDS. The full target SDS follows in the user message.

All 100 main-study SS requests for Identifiers have the same system prompt fingerprint (`94234133582c`, the first twelve hexadecimal digits of SHA-1) in the [case ledger](evidence/cases.csv). It covers the full system prompt, including the shared instructions and schema.

## S15. Scoring sensitivity

In `Source_Headings` and `Context`, the [v8 scorer](../../paper_experiments/thematic_r2_r5_scorer_v8_20261217/scorer.py) distinguishes explicit section markers and nested outlines from ambiguous decimal prefixes. For a bare decimal followed by whitespace, the text must match a recognized heading or start with a recognized multi-word heading before the scorer strips the number. Thus `8.2 Exposure controls` loses its section number, while `8.2 µm` and `8.3 µm` remain distinct. The [regression check](../../paper_experiments/v8_numeric_scope_20261217/README.md) compared v8 before and after this correction. All 5,841 archived records, including the 3,300 main-study responses, yielded identical results. This check is separate from the v7 versus v8 comparison below.

[Table S40](Supplement-R4-25.pdf#page=32) compares v8 with v7, holding responses, references and case weights fixed. The [builder](build_v8_supplement.py) uses the [matched ledger](evidence/scorer-pairs.csv) for the five primary models and the separate MLX and Qwen4 comparisons. The [contrast ledger](evidence/ancillary.csv) includes both scoring versions for 31B versus Qwen4 and Qwen4 Low versus None. The [source review](../../paper_experiments/v8_source_audit_20261217/README.md) covers all 44 changed responses in the wider archive, including 16 in the main study. Rules were selected after inspecting discrepancies. The paired SDS bootstrap conditions on that selection.

## S16. Pooled fact F1 for commercial and open-weight models

[Table S41](Supplement-R4-25.pdf#page=33) reports two descriptive comparisons for each of the 35 subsets in Sections 6.1–6.5. Run `python -B build_pooled_comparisons.py` in this directory to reproduce the [counts, scores and gaps](evidence/pooled-comparisons.csv) and [LaTeX rows](data/pooled-comparisons.tex) from the [case ledger](evidence/cases.csv).

Within each subset, sum TP, FP and FN for the commercial group (Carbon and Sol), for the open-weight group (31B, Qwen4 local Low and E4B) and for each open-weight model separately. Compute fact F1 in percent as `200 TP / (2 TP + FP + FN)`. From the commercial score, subtract the pooled open-weight score (`all_open_gap_pp`) and, separately, the highest individual open-weight score (`gap_pp`). Round only after subtraction. Each model covers the same tasks. The last two rows follow Section 6.4 and exclude SS. Selecting the best open-weight model on the same data favours that side of the comparison. The selected model can change with the subset. The intervals for mean case scores do not apply to these gaps.

## S17. Precision, recall and agreement across configurations

[Tables S42 and S43](Supplement-R4-25.pdf#page=34) use the 3,300 main responses. Run `python -B build_agreement.py` to join the [scored cases](evidence/cases.csv) to the [projected EM results](evidence/projected-em-cases.csv) by response SHA-256. The [script](build_agreement.py) writes the [pooled scores](data/property-tradeoff.tex) and [counts by theme](data/target-agreement.tex). It checks each property comparison by condition and with each SDS omitted in turn. It also reports Carbon image ZS mismatches by FP and FN status and the number of themes with discrepancies for each of the 300 SDS–configuration combinations.
