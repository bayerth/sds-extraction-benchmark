# SDS Extraction Benchmark

**[Supplementary material (PDF, 34 pages)](paper/r4-25/Supplement-R4-25.pdf)** · [Manuscript (PDF, 25 pages)](paper/r4-25/R4-25.pdf) · [Evidence index](paper/r4-25/supplementary-thematic-R4.md) · [Reproduction guide](R4_GITHUB_RELEASE.md)

This repository accompanies *Benchmarking Large Language Models for Safety Data Extraction* by Thomas Bayer, Sören Berlinger and Jonas Grill. It contains the research software, benchmark data and supplementary material for the revised manuscript submitted on 17 December 2026.

The benchmark covers ten English and German safety data sheets (SDSs) and eleven extraction themes. Five models, two input formats and three prompt strategies produced 3,300 responses. The analysis measures schema validity, projected exact match, content agreement and fact-level agreement.

## Find the data

| Resource | Contents |
|---|---|
| [Supplement, Sections S1–S17](paper/r4-25/Supplement-R4-25.pdf) | Tables S1–S43, additional comparisons, source audits and scoring sensitivity |
| [Schemas](schemas_thematic_r2-r2/) and [reference annotations](ground_truth_thematic_r2-r5/) | R2-r2 extraction schemas and R2-r5 reference objects |
| [Worked examples](paper/r4-25/demonstrations/) and [methodological notes](paper/r4-25/SDS_EXTRACTION_SUPPLEMENT.md) | Prompt construction and pilot studies |
| [Case scores](paper/r4-25/evidence/scorer-pairs.csv) and [analysis tables](paper/r4-25/evidence/) | Paths and SHA-256 digests of archived responses, matched v7 and v8 scores, and derived results |
| [Edition list](paper_experiments/r425_release_20261217/editions.csv) | Supplier documents, source locations and checksums. The original supplier PDFs are excluded from redistribution. |

## Reproduce the analysis

Download or clone the full repository. Start with the [offline reproduction guide](R4_GITHUB_RELEASE.md) for the tested Python and LaTeX environment. With the [analysis dependencies](paper_experiments/r425_release_20261217/requirements.txt) installed, run the following command from the repository root.

```sh
python -B paper_experiments/r425_release_20261217/reproduce.py
```

The replay uses archived model responses. It checks the [file inventory](R4_GITHUB_FILES.txt) and [checksums](R4_GITHUB_SHA256.txt), recomputes scores and statistical comparisons, and rebuilds the two PDFs in a temporary directory. It requires no API credentials or new inference. Earlier reports retain the scoring rules used at the time. The main analysis uses [scorer v8](paper_experiments/thematic_r2_r5_scorer_v8_20261217/scorer.py).

## Public data preparation

This edition uses project-relative paths and neutral record labels in place of service identifiers. It omits account metadata, provider fingerprints, internal reasoning traces and encrypted response metadata. Request times are reduced to dates where applicable. Elapsed times and token counts are retained. The final model answers used for evaluation, reference annotations, scoring rules and results are unchanged. The source inventories and archives were rebuilt with hashes of the public records. Earlier experiment reports describe the collection process. Use the [reproduction guide](R4_GITHUB_RELEASE.md) for the public snapshot.

## Citation

Bayer, T., Berlinger, S. and Grill, J. (2026). *SDS Extraction: Thematic Schemas, Prompts, Reference Annotations and Evaluation Software*. Analysis snapshot of 17 December 2026. [BibTeX entry `sdsPipeline`](paper/r4-25/sds-project.bib).
