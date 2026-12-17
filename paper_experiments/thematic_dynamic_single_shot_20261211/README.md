# Dynamic Single-shot pilot for eleven SDS themes

The Abamectin pilot pairs Zero-shot with one same-theme demonstration.
Each demonstration contains a pinned excerpt from desderman or PanReac
Acetic Acid and its thematic R2-r2 answer. The demonstration uses the
same schema that the base prompt supplies for the target. Each example
is selected by theme and carries source, excerpt, and schema provenance.
The examples use bounded excerpts and do not claim to annotate the entire
demonstration SDS. One example reaches each request.

| Theme | Demonstration |
| --- | --- |
| Identifiers | PanReac, Section 1.1 |
| GHS Classification | PanReac, Section 2.1 |
| GHS Labeling | PanReac, Section 2.2 |
| Physical and Chemical Properties | PanReac, Section 9.1 excerpt |
| Safety-related Properties | PanReac, Section 9.1 excerpt |
| First Aid | desderman, Section 4 |
| Firefighting | PanReac, Section 5 |
| Accidental Release | desderman, Section 6 |
| Handling and Storage | PanReac, Section 7 |
| Personal Protection | desderman, Section 8.2 |
| TRGS 510 Storage Class | desderman, Section 7 storage-class entry |

Seven Abamectin reference files are byte-identical copies from R2-r2.
Four pilot references were added from the PDF and the existing Section 2
annotation: identifiers, classification, physical/chemical properties,
and safety-related properties. See reference_provenance.json. These
are single-reviewer pilot annotations. The frozen paper references,
prompts, and schemas were preserved.

## Commands

Use the loaded E4B GGUF Q4_K_M instance `gemma-4-e4b-gguf`. Both arms
use full PyMuPDF text, reasoning low, context 131072, temperature 0,
output cap 32768, and a 1800-second timeout. Run the arms sequentially.

```bash
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_20261211/run.py run --arm zero-shot
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_20261211/run.py run --arm single-shot
```

Zero-shot makes ten new requests. The matching Handling and Storage
response is reused after verifying the stored prompt hash, input length,
and raw response digest. Single-shot makes eleven new requests. The two
arms write to separate directories under
`real_runs/thematic-dynamic-single-shot-abamectin-20261211/`.

Once both finish, run the offline paired comparison:

```bash
.venv/bin/python paper_experiments/thematic_dynamic_single_shot_20261211/run.py compare
```

The report uses the original thematic R2-r2 scoped content and fact
policies for both arms. Empty/empty LGK has undefined F1. The `check`
command verifies the frozen inputs and the eleven prompt pairs. All
twenty-one mock requests and eleven scoring pairs passed offline.
The live endpoint was not contacted during preparation.

## Observed coverage and partial comparison

The eleven Single-shot responses completed and parsed, with seven
schema-valid. The registered Zero-shot arm has no new responses. The
archived Handling and Storage baseline is the only matched control.
That pair improves native strict and fact F1 from 0 to 60.61%, with
schema violations increasing from two to four. Removing only
Source_Headings from copies gives 60.00% versus 78.79%.
See partial_comparison.json for all Single-shot scores and both
Handling and Storage ledgers. Ten controls remain pending.

## Complete paired evaluation

The ten missing Zero-shot requests completed on 2026-12-11. The archived
Handling and Storage control supplies the eleventh pair. All 22 responses
were parsed, with zero terminal API failures. The 22 saved prompt hashes
and target input lengths match the reconstructed prompts. Native metrics
use the frozen R2-r2 scoped scorer, including schema-invalid outputs.
See completed_comparison.json for exact counts, all response hashes,
and matched fact gains/losses.

| Theme | Zero-shot content / fact F1 (%) | Dynamic Single-shot content / fact F1 (%) |
| --- | ---: | ---: |
| GHS Classification | 14.29 / 13.89 | 5.00 / 4.76 |
| Physical and Chemical Properties | 40.00 / 40.00 | 10.00 / 10.00 |
| Safety-related Properties | 0.00 / 0.00 | 0.00 / 0.00 |
| Identifiers | 71.43 / 71.43 | 50.00 / 50.00 |
| GHS Labeling | 26.09 / 25.93 | 25.00 / 25.00 |
| First Aid | 0.00 / 0.00 | 0.00 / 0.00 |
| Firefighting | 0.00 / 0.00 | 0.00 / 0.00 |
| Accidental Release | 76.92 / 71.43 | 74.07 / 71.43 |
| Handling and Storage | 0.00 / 0.00 | 60.61 / 60.61 |
| Personal Protection | 0.00 / 0.00 | 12.90 / 11.76 |
| TRGS 510 Storage Class | Undefined | Undefined |
| Pooled | 17.87 / 17.39 | 22.37 / 21.94 |

Zero-shot has three schema-valid responses (661 validation violations);
Single-shot seven (21 violations). Equal theme weights over ten defined
pairs give +0.89 pp content F1 and +1.09 pp fact F1. Handling and Storage
and Personal Protection improve on both metrics. Accidental Release has
unchanged fact F1 and lower content F1. Both returns are empty for the
TRGS 510 Storage Class, consistent with the empty reference.

The diagnostic removes only Source_Headings from copies of each
response and reference, with field paths and all other scope preserved.
Fact F1 then improves for First Aid (0 to 100%), Firefighting (86.67 to
100%), Handling and Storage (60.00 to 78.79%), and Personal Protection
(0 to 82.35%). This diagnostic can remove scope information. The official
scoring still applies and the artifacts are unchanged. The result is a
one-document, one-observation pilot. It does not show a consistent
benefit across the eleven themes.
