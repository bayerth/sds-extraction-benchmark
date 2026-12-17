# Thematic R2 release, rescoring and E4B real-run preparation

Four thematic schemas,40 paper references, a coordinated prompt, a scoped
content/fact scorer and a GT-blind legacy projection are released as
`thematic-r2-20261210`. Section R4 and all historical experiments remain unchanged.
The original640-cell ledger and all640 raw attempts (638 scored;2 API failures)
are snapshotted. Four-model rescoring is complete. **No model calls were made.**

## Manual E4B start and resume

```bash
uv run paper_experiments/thematic_r2_20261210/run.py run --retry-api-failures-only
```

Use the same command to resume. Inspection without generation:

```bash
uv run paper_experiments/thematic_r2_20261210/run.py check
uv run paper_experiments/thematic_r2_20261210/run.py status
```

After real answers exist, evaluate saved answers without generation:

```bash
uv run paper_experiments/thematic_r2_20261210/run.py evaluate
```

| Setting | Prepared value |
| --- | --- |
| LM Studio instance ID | **gemma-e4b-4bit** (user-supplied new ID) |
| Model guard | Gemma E4B, GGUF Q4_K_M, llama.cpp, vision, loaded context≥131072 |
| Reasoning | Low requested, matching the thematic comparison |
| Target | Ten paper SDS, all four thematic schemas |
| Strategies | Zero-shot and zero-shot-CoT, no demonstrations |
| PDF modes | Full-document PyMuPDF and all-page150DPI images |
| Repetitions | 1, matching the thematic baseline |
| Planned calls | 10×4×2×2=160 |
| Limits | Context131072, output32768, timeout1800s, temperature0 |
| Processing | Unicode preserved; literal-null-only-v2 |

YAML: `configs/thematic-r2/gemma-e4b-4bit-real-low.yaml`.
Use this launcher, which installs the version-owned scorer and prompt; the
generic default runner alone is not the R2 experiment. Preparation verified a
mock native model catalog only. Actual server availability, alias, quantization,
vision and loaded context are checked when the user explicitly starts run.
Effective reasoning effort remains backend-dependent, not proved by requesting Low.

Output is isolated under `real_runs/thematic-r2-20261210/gemma-e4b-4bit/real-low/`:
raw, text-cache, timestamped evaluations, console+file transcripts in logs/,
and previous_invocations/ snapshots before a nonempty raw root is resumed.
API-only continuation is enforced in YAML even if the redundant CLI flag is
omitted. Saved successful and parse/schema-invalid answers are retained; only
missing/API-failed calls qualify. Technical failures stop after durable storage.
There is no blanket retry, overwrite or automatic second invocation. Input/config/
package hashes and exclusive locks prevent mixed-revision or concurrent resume.
The160-request protocol remains a thematic experiment; the separate16-section
main plans are neither redirected nor started.

## Inputs and scoring

- `schemas_thematic_r2/`: four closed schemas; shared `$defs` avoid repeating the
  measurement contract at every property.
- `ground_truth_thematic_r2/`:40 sparse, source-owned references.
- `prompts/thematic/r2/`: one coordinated schema-driven prompt; exact original
  thematic CoT instruction is retained here in zero-shot-cot.txt.
- `CONTRACT.md`: migration, presence, identity, status and metric rules.
- `SOURCE_REVIEW.md`, source_review/ and reference_migration.json: inherited
  provenance and targeted source corrections/additions. This is not a new
  independent audit of every inherited fact or all16 source sections.

Primary policy: thematic-r2-scoped-content-v1. Companion:
thematic-r2-scoped-facts-v1. Units, statuses, category prefixes and finite role
labels have documented bounded equivalences; scientific numbers/units are not
fuzzily repaired or converted. Material, conditions and procedure ownership remain
scored; unknown output is retained as errors. No TN credit for absent optional
fields/default false flags. Source label/sequence metadata do not pad primary F1.

## Completed historical rescoring

The new four-model report is under the timestamped rescoring directory identified
in evaluation_receipt.json. It includes all640 planned cases,638 scores,
per-document/theme/input/prompt tables, scoped unit/fact/record diagnostics,
projected answers and their schema validation. Archived responses remain raw;
derivative projections are separately labeled. The two original E4B API failures
remain excluded, and the original31B recoveries replace failures exactly once.
The common four-model denominator is158 cases per model.

The report compares historical native F1, R2 on the same inherited facts, and R2
on expanded/qualified references. None is a new generation result. New upper-
limit fields were intentionally excluded from the old prompt/schema; old answers
must not be judged as if they were generated under R2. Unit/weight changes also
prevent interpreting a score difference as model improvement. Raw legacy schema
validity, projected validity, projected EM and new generation validity are distinct.
No manuscript result table or old evaluation was replaced.

Read `REPORT.md` for conclusions. `verification.json` records40 reference
selfchecks,18 ownership/status/equivalence regressions,6 runtime/quantization/
resume controls,160 actual offline request preparations,160 synthetic native
evaluation rows and a160-result native summary. Synthetic scores are not model
results. The contract was frozen before rescoring, with prior error audits openly
identified as its basis. Both journals contain conditions, results and limits.
