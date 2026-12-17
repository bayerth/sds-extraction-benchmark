# Thematic R2-r5 scorer v8

This opt-in evaluator compares fixed answer receipts against the R2-r5 reference using R2-r2 schemas. It imports the frozen v7 scorer. No generation configuration, reference, historical answer, paper table or production default changes. The rules were developed after inspecting zeros in these data. Treat differences as an in-sample measurement sensitivity analysis.

## Scoring

Use the public functions in `paper_experiments.thematic_r2_r5_scorer_v8_20261217.scorer`. Both sides pass through the same normalization on copies. For example, with the project root on the Python path

```python
from paper_experiments.thematic_r2_r5_scorer_v8_20261217 import scorer
facts = scorer.evaluate_fact_based(prediction, reference)
fields = scorer.evaluate_fields(prediction, reference, schema)
```

- For passages in five narrative themes (sections 4–8), remove structural section labels matching the theme, numeric outline headings, the generic safety data sheet header and outline prefixes on recognized subheadings. Preserve substantive headings and qualifiers, including the inherited special 8.3 PPE summary rule. Bare numeric Context values are retained.
- A single decimal followed by whitespace can introduce a measurement. Strip it only for known headings or extensions of known multi-word headings. Thus `8.2 Exposure controls` loses its outline number while `8.2 µm` retains its value. This rule uses the inherited English and German heading vocabulary, field names and PPE titles on both sides. Explicit section markers and nested outlines remain separate. Unrecognized headings may keep their numbers. See the [paired regression check](../v8_numeric_scope_20261217/README.md).
- Normalize spaces in numeric °C/°F and the cm3 spelling. There is no numeric tolerance or unit conversion. For hand protection only, drop a self-repeated Material qualifier when the identical Text is already labelled as a material. No fuzzy matching of misspellings or blanket removal of scope.
- Validate the original parsed response before any changes. The keys columns are a separate sensitivity analysis. Remove whitespace only if a key declared in the theme schema results and there is no collision. The repaired object is never used for primary scores or validity.

## Offline reproduction

From the repository root, use the existing environment with the archived receipts present. The commands regenerate this directory's CSV outputs using the fixed sources.json snapshot. Keep that manifest fixed for this analysis.

```sh
v=paper_experiments/thematic_r2_r5_scorer_v8_20261217
.venv/bin/python -m unittest discover -s "$v" -p test_v8.py
.venv/bin/python "$v/rescore.py"
.venv/bin/python "$v/report.py"
.venv/bin/python "$v/verify.py"
(cd "$v" && shasum -a 256 -c checksums.sha256)
```

## Interpretation

- cases.csv contains the source path and SHA-256, validity, paired scores, counts and diagnostic flags. changes.csv filters on any changed primary metric or count including projected exact match. Fact and content F1 are percentages. Exact match is an indicator or its average on a 0–1 scale. Pooled F1 uses total counts. The primary ranking uses mean per-case fact F1, with ties sharing rank.
- model.csv, doc.csv, theme.csv, mode.csv and strategy.csv summarize available results. A zero denominator has undefined F1. Empty completions and API errors have separate statuses. Nonempty unparseable answers are evaluated as failed extractions. Temperature probes repeat selected inputs and are kept separate.
- rankings.csv uses only jointly defined document/theme/mode/prompt keys within a panel. Main covers the five R4-25 systems. Extended adds Qwen4 None, Qwen4 API and Gemma 12B None. A missing 12B response and one extra defined 12B case make the common denominator 623. MLX Low/None are E4B. Precision covers the matched five of six diagnostic prompts. The original 840 v7 cases are included by receipt hash. Earlier section-level experiments including Nemotron are outside this thematic scoring contract.
- The hosted31 comparison uses the first 30 hosted Low receipts. One case has undefined F1 and one was empty at the token limit. hosted_with_empty.csv counts that failure as zero on its 22 reference facts. Time-dependent partial runs and small diagnostic panels cannot establish a full-run ranking. No significance inference is made.
