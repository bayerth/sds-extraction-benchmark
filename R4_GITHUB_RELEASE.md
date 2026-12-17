# Reproduce the SDS Extraction Benchmark, R4-25

[Manuscript, 25 pages](paper/r4-25/R4-25.pdf) · [Supplement, 34 pages](paper/r4-25/Supplement-R4-25.pdf) · [Evidence index](paper/r4-25/supplementary-thematic-R4.md) · [Pilot studies](paper/r4-25/SDS_EXTRACTION_SUPPLEMENT.md)

The 17 December 2026 analysis uses R2-r2 prompts and schemas, R2-r5 references, scoring version 8 and local Qwen4 Low. Earlier reports retain the experimental settings and scores at the time of collection. Use the commands below for the current results.

## Public data preparation

This edition uses project-relative paths and neutral record labels in place of service identifiers. It omits account metadata, provider fingerprints, internal reasoning traces and encrypted response metadata. Request times are reduced to dates where applicable. Elapsed times and token counts are retained. The final model answers used for evaluation, reference annotations, scoring rules and results are unchanged. The source inventories and archives were rebuilt with hashes of the public records. Earlier experiment reports describe the collection process. Use the [reproduction guide](R4_GITHUB_RELEASE.md) for the public snapshot.

## Verify the public copy

Clone this repository or extract its full source archive. Run the following commands at the repository root. The [manifest](R4_GITHUB_FILES.txt) lists the evidence and documentation included in the public copy.

The [SHA-256 inventory](R4_GITHUB_SHA256.txt) includes the manifest and every listed file except the inventory itself. Preserve line endings. The verification script also checks local Markdown links and sanitized evidence archives. The paired Qwen4 archive contains the original v7 projected exact matches, while the current paper directory contains v8.

```sh
python3 -B paper_experiments/thematic_manuscript_r4_20261213/verify_release.py
```

## Recompute the results and rebuild both PDFs

The clean run used Python 3.14.2 and TeX Live 2025 with latexmk, pdfLaTeX and BibTeX. Install the [analysis dependencies](paper_experiments/r425_release_20261217/requirements.txt) in a separate environment. The root development dependencies include a sibling connector for inference. The replay works without that connector, model weights, provider credentials or supplier PDFs.

```sh
python3 -m venv .replay
.replay/bin/python -m pip install -r paper_experiments/r425_release_20261217/requirements.txt
.replay/bin/python -B paper_experiments/r425_release_20261217/reproduce.py
```

Run without Python optimization so that assertions remain active. After installation, the [replay](paper_experiments/r425_release_20261217/reproduce.py) runs offline. It verifies the release, creates a temporary workspace without the distributed results or PDFs, runs the v8 tests and [rescores the responses](paper_experiments/r425_release_20261217/score.py). It then runs the paper builders, compares every generated table input and evidence file byte for byte and compiles both PDFs. It compares all pages rendered at 120 dpi, since PDF metadata may vary. A different TeX distribution or font version can affect rendering even if the data match. The temporary workspace is discarded after the run.

## Evidence and scope

| Analysis | Evidence and checks |
|---|---|
| Main benchmark | 3,300 responses across five models, two inputs, three prompts, ten SDSs and eleven themes. Parsing, schema validation, both scorers, projected exact matches, resource counts, bootstrap comparisons and post hoc analyses are checked. |
| Additional comparisons | 440 E4B MLX responses plus 660 Qwen4 API None and 660 local Qwen4 None responses. The Low arm is shared with the main study. The [paired scores](paper/r4-25/evidence/scorer-pairs.csv) cover 5,060 unique responses. The broader historical v8 ledger also contains 781 observations outside this comparison. |
| Earlier four-theme study | 632 separate responses use their stored parsed objects, R2-r1 references and the historical scorer. No v8 scores are substituted for these observations. |
| Archived usage | The main benchmark accounts for 64,128,138 tokens. Combining the 5,060 records with the [988 earlier usage records](paper_experiments/r425_release_20261217/earlier-usage.csv) gives 115,493,059 tokens for 6,048 responses, including the 632 earlier observations once. The additional 356 records are needed only for token accounting. |
| Source-based checks | The [edition list](paper_experiments/r425_release_20261217/editions.csv) identifies the ten source files by digest. Position analyses use the supplied [anchors](paper/r4-25/evidence/position_anchors.csv) and [pilot observations](paper/r4-25/evidence/position_pilot.csv). The [property audit](paper/r4-25/evidence/property-fp-audit.csv) supplies the classifications of 969 false positives. The [source review](paper_experiments/v8_source_audit_20261217/cases.csv) and [match records](paper_experiments/v8_source_audit_20261217/matches.csv) document the 139 additional matches in 16 main responses. |

The separate development estimate is based on historical aggregates. The 570 development turns used 758,736,231 input and 2,939,230 completion tokens. The 7,944 earlier baseline and pilot calls used 147,110,193 input and 18,211,207 completion tokens. Together these give 926,996,861 tokens, or 1,042,489,920 including thematic evaluation. Private development logs are excluded.

The replay checks the analysis of fixed responses and annotations. It cannot repeat model generation, independently reconstruct the human or AI-assisted judgments, or remeasure latency. Checking the annotations and positions against the originals requires the cited SDS editions. The release includes the manuscript illustration and selected excerpts, without complete supplier PDFs. Early pilots are documented in the historical reports. Some lack the complete original request logs or deployment details needed for an independent rerun.
