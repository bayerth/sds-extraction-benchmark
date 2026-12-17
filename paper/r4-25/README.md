# R4 proof with a five-model overview

This is the working 25-page manuscript as of 17 December 2026. Edit the sources in `paper/r4-25/`. The long R4 manuscript and the accepted proof in `paper/r4-25-results/` remain separate snapshots. The Results section opens on page 15. Table 5 on page 15 shows five overall rows followed by six input and prompt combinations, each with the same five models. Table 7 on page 17 shows how their ranking varies by theme. The 34-page supplement has separate pagination. [Section S14](Supplement-R4-25.pdf#page=28) reproduces the [full single-shot system prompt for Identifiers](demonstrations/identifiers-system-prompt.txt), including the schema, extraction instructions and [worked example](demonstrations/identifiers-single-shot.txt).

## Theme names

Use italics for the eleven named extraction themes, monospace for literal schema names and JSON keys, and regular type for general descriptions. For example, the theme *First Aid Measures* uses the schema `World_First_Aid_Measures` with the field `Following_Eye_Contact`. The table builders share the display names in [theme_labels.py](theme_labels.py). Keep the original keys in the data, prompts and JSON examples.

## Results data

Table 3 describes the factorial design. Sections S1 and S2 of the supplement explain how archived results contributed to it. Old filenames retain the letters used in the analysis archive so existing links continue to work. All 3,300 responses in the main study use the same prompt revision. The separate 632 earlier responses appear only in the supplement.

- [Table 5 data](evidence/panel-e-overview.csv) contains five overall results followed by 30 model, input and prompt combinations. The main analysis uses local Qwen4 at reasoning Low. Supplement S7 compares local and API deployments at None. S8 pairs local None with local Low.
- [Detailed results](evidence/panel-e-by-theme.csv) contains 330 combinations of model, input, prompt and theme. Table 7 averages content and fact F1 across the six conditions within each model and theme.
- [Projected exact matches](evidence/projected-em-cases.csv) records the binary decision and response digest for every cell. In the aggregate files, `n` counts responses, `defined` counts defined case scores, `valid` counts schema-valid responses, `exact` counts complete projected matches and `em` gives their percentage of all responses. `content` and `fact` average defined case F1 scores. Precision, recall and pooled F1 use summed TP, FP and FN. Open lists have no fixed set of absent facts for calculating true negatives.
- In the full project checkout, run the paired builders first (see below), then run `python -B build_results.py` from this directory using the project environment. This rebuilds the three CSV files and two table inputs offline. The script replays the v8 projection on archived responses, checks response hashes, case scores and counts, then verifies aggregates against the [current paired ledger](evidence/cases.csv). The standalone ZIP already contains the generated inputs.

## Build

The manuscript embeds the rows of Tables 5–9 directly in `R4-25.tex`. Its six source files belong in one directory. The supplement still uses subdirectories. The analysis retains the five generated row files for comparison. After updating the results, copy the changed rows between the corresponding table comments in the manuscript. The release replay checks these rows against the regenerated files.

In the GitHub release, follow the [reproduction guide](../../R4_GITHUB_RELEASE.md) to start from archived responses in a clean workspace. The standalone typesetting archive contains the generated inputs for both PDFs.

In the full project checkout, rebuild the v8 results with the project Python from this directory.

    python -B build_comparisons.py
    python -B build_comparison_tables.py
    python -B build_v8_supplement.py
    python -B build_results.py
    python -B build_pooled_comparisons.py
    python -B build_agreement.py
    python -B build_document_groups.py
    python -B build_model_groups.py
    python -B build_position.py

The paired analysis verifies the archived responses and substitutes the 660 Low responses for the matching local None responses. The comparison tables use the same document bootstrap as before, with new simultaneous intervals for the updated five-model matrix.

Sections 6.1–6.5 and [Table S41](Supplement-R4-25.pdf#page=33) compare the pooled commercial fact F1 with the highest pooled fact F1 of a single open-weight model in each subset. Both also report gaps relative to all three open-weight models pooled. The [builder](build_pooled_comparisons.py) runs offline on the included case ledger and reproduces the [counts and gaps](evidence/pooled-comparisons.csv) and [table rows](data/pooled-comparisons.tex). These post hoc comparisons are descriptive.

[Supplement S17](Supplement-R4-25.pdf#page=34) compares pooled precision and recall and counts document–theme pairs without a full fact match across 30 configurations. The [offline script](build_agreement.py) reproduces Tables S42 and S43, checks the direction of the property contrasts by condition and after omitting each SDS, and verifies the Carbon image ZS breakdown and the minimum number of themes with discrepancies per SDS and configuration.

Section 6.5 and the last three rows of Table S8 report a post hoc comparison of text SS minus ZS for the three open-weight and two commercial models. The [group ledger](evidence/text_ss_groups.csv) includes their changes, the paired difference, pointwise intervals and per-document means. The [supplementary index](supplementary-thematic-R4.md#ss-effects-by-model-group-on-text) explains the weighting.


The [Discussion on reliability and human review](R4-25.pdf#page=19) and [Supplement S12](Supplement-R4-25.pdf#page=22) describe the source review of all 969 property false positives for five models with zero-shot page images. [Table S32 and Figure S2](Supplement-R4-25.pdf#page=23) compare the models. [Tables S33 and S34](Supplement-R4-25.pdf#page=24) give counts per SDS and theme. The [audit ledger](evidence/property-fp-audit.csv) records each decision. Run `python -B check_property_audit.py` to verify Tables S31–S34 and the counts in Figure S2. See the [replay instructions](supplementary-thematic-R4.md#s12-source-audit-of-property-false-positives) for the full checkout.

The [Discussion on document characteristics](R4-25.pdf#page=20) and Supplement S11 (Tables S24–S30) examine source position. [Section S13](Supplement-R4-25.pdf#page=25) compares position by input mode and prompt across all five models (Tables S35–S39 on pp. S–25 to S–27). Section S11.4 reports the five separate model fits and sensitivity to omitting each SDS. The [position analysis](build_position.py) runs offline with Python 3.10 or later and NumPy. It uses the included section boundaries and case scores, with a separate ledger for the Abamectin pilot. See the [supplementary index](supplementary-thematic-R4.md#s11-source-position-and-extraction-quality).

Section 6.3 and Supplement S9 (Tables S16–S18) compare language and numbered subsections. The [document analysis](build_document_groups.py) runs independently with Python 3.9 or later and the included case files. It writes the [per-SDS means](evidence/documents.csv), [permutation tests](evidence/document_contrasts.csv) and three LaTeX table inputs. Group comparisons weight each SDS equally unless marked as weighted by defined targets.

Sections S9.1 and S9.2 (Tables S19–S22) repeat the analyses by model. Run the [model comparisons](build_model_groups.py) after the document analysis. Both scripts run offline from the archive. The second script writes four table inputs, [50 document means by model](evidence/model_documents.csv) and [70 contrasts](evidence/model_contrasts.csv). The [supplementary index](supplementary-thematic-R4.md) explains the three Holm families.

Run the following commands in this directory with TeX Live, pdfLaTeX, BibTeX and latexmk installed.

    latexmk -pdf -interaction=nonstopmode -halt-on-error R4-25.tex
    latexmk -pdf -interaction=nonstopmode -halt-on-error Supplement-R4-25.tex

The included LaTeX inputs are sufficient to build both PDFs offline. The project copy also contains a separate draft response to reviewers, excluded from the typesetting archive. The Markdown index and methodology notes link to the larger research repository for the full analysis and inference records. No supplier PDF is included.

## Crosswalk from the long manuscript

| Original R4 | 25-page proof | Supplement |
| --- | --- | --- |
| Tables 1–5 | Tables 1–5, with a factorial design in Table 3 and projected EM in Table 5 | Sections S1–S2 |
| Table 6 and Figure 5 | Section 6.1 | Table S1 and Figure S1 |
| Tables 7–8 | Tables 6–7 | |
| Tables 9–11 | Current-prompt subsets in Section 6.4 | Tables S2–S4 |
| Table 12 | Table 5 | |
| Tables 13–17 | Sections 6.1 and 6.5 and Table 8 | Tables S5–S9 |
| Tables 18–20 | Table 9 | Tables S10–S12 |
| Table 21 | Section 7 | Table S13 |
| Deployment comparison in the original index | Local Qwen4 Low in the main study | Table S14 (both deployments at None) and S8 (local None versus Low) |

[Section 7](R4-25.pdf#page=19) discusses transfer of the prompts and schemas from Gemma to local Qwen4. The table on supplement page S–10 compares all eleven themes for E4B, Qwen4 and 31B. The Discussion distinguishes changes in factual agreement from changes in schema validity.

Table 8 extracts the prompt estimates from the first two blocks of Table S6 and the last column from the model estimates in Table S9. Table 9 shows each difference in effects with its simultaneous interval. Tables S10–S12 add pointwise intervals and adjusted p-values. The three `*_pairs.csv` files in `evidence/` contain the recalculated contrasts and bootstrap diagnostics. Tables 9 and S10–S12 use first minus second in the order Carbon, Sol, 31B, Qwen4, E4B. When the source gives the reverse pair, the new interval is [−upper, −lower] and the two-sided p-value stays the same. The Discussion reads the Carbon–Qwen4 row in reverse to discuss the Qwen4 gain.

## Scoring and sensitivity

[Section S15, Table S40](Supplement-R4-25.pdf#page=32) compares the primary v8 scores with v7 on identical responses. See the [paired scores](evidence/scorer-pairs.csv) and [bootstrap estimates](evidence/ancillary.csv). The v8 supplement builder requires the frozen [v8 replay](../../paper_experiments/thematic_r2_r5_scorer_v8_20261217/README.md) in the project checkout. Historical Panel C retains its original evaluation. Generation-time reports may show earlier scores.
