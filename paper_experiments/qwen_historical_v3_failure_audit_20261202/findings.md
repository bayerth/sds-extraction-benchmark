# Historical Qwen V3 failures: source audit — 2026-12-02

## What the archive establishes

The early Qwen development phase is present in **tmp/v3**, with Abamectin,
qwen/qwen3.8-27b, prompt variantv3-3ab9af3e, document-prefix-v1, prompt-only
output. No Qwen-model record or Qwen text mention was found in tmp/v2.
The v2/v3 directory labels refer to historical prompt/output series, not the
later unified V2.0.1+ schema family. Original JSON outputs use flat section
fields rather than the later numbered-subsection namespaces. Their exact
historical schema bytes are not bound by these metadata; do not substitute the
current schema files and call them the original request schemas.

The archive provides **direct evidence of a reasoning-dominated, unusable model
output**, plus repeated retained no-response failures. Both predate the first
specifically attributed low result and the archived off/none comparison.
It does **not** retain a failing request tagged xhigh, a provider exception class,
a Python traceback, or the internal reasoning stream of the timed-out attempts.
Consequently distinguish the verified observations from the user's default/xhigh
and generation-loop attribution. No need to invent a causal exception trace.

All relevant original JSON files are copied byte-for-byte under sources/.
All times below are **UTC**. Paths in the table are relative to the project root;
identical copies exist at this package's sources/<same path>.

## Concrete locations

| Evidence | Source location / pointer | Observation |
| --- | --- | --- |
| Direct generation failure | tmp/v3/qwen--qwen3.8-27b/cot/pymupdf_16_OTHER_INFORMATION_qwen--qwen3.8-27b_cot_SDS_Abamectin_EN_Merck_v3-3ab9af3e_document-prefix-v1.json, lines14,16–35 | Timestamp2026-11-17; PyMuPDF/cot/section16. Stored completion6525, reasoning6524tokens; latency256.452s. Reasoning-like raw text,11959trailing whitespace characters, no usable schema-valid extraction. |
| Single failed section16 retry | tmp/v3/qwen--qwen3.8-27b/runs/20261118T193359.010824Z.json, lines59–66 and1145–1155 | 2026-11-18 start; PyMuPDF/zero-shot-cot. saved1/skipped15; api_failures[0] identifies section16 and generic error; recorded model_time1801.378533s. |
| Single failed section11 retry | tmp/v3/qwen--qwen3.8-27b/runs/20261119T104618.244409Z.json, lines59–66 and1145–1155 | 2026-11-19 start; PyMuPDF/cot. saved1/skipped10; api_failures[0] is section11; model_time1200.060501s; statusinterrupted. |
| Repeated section11 failure | tmp/v3/qwen--qwen3.8-27b/runs/20261119T123522.384967Z.json, lines59–66 and1145–1155 | Same condition,2026-11-19 start; model_time1200.118974s; saved1/skipped10; statusinterrupted. |
| Grouped persistent failures | tmp/v3/qwen--qwen3.8-27b/runs/20261118T080300.472393Z.json and20261118T140953.126327Z.json, api_failures[0..2] andrun_statistics | PyMuPDF/cot; sections11/12/15 fail together. saved3/skipped13; model_time5403.956s and5403.948s respectively, consistent with roughly1800s per attempt; no per-attempt exception class stored. |
| Known successful low result | tmp/v3/qwen--qwen3.8-27b/cot/pymupdf_11_TOXICOLOGICAL_INFORMATION_qwen--qwen3.8-27b_cot_SDS_Abamectin_EN_Merck_v3-3ab9af3e_document-prefix-v1.json | Timestamp2026-11-19, latency749.111770s, parseok, no schema errors. Low attribution is separately user-confirmed in paper_experiments/qwen_low_reasoning_20261119/manifest.json. |

Every retained error entry in these Qwen run reports stores exactly:
`Error: No valid response from API.` The first reported failure already occurs
in20261117T052200.910816Z.json (section15/16), before the selected direct-output
example. The single-failure retry records above provide cleaner condition/time
attribution than the initial full matrix's aggregate latency.

## Direct raw-output evidence

The section16 response contains26047characters. Its last11959characters are
whitespace; the final substantive passage is still considering the ambiguous
NFPA/HMIS layout and restarts the source heading. Earlier passages revisit the
same ratings and extraction decisions. The stored usage is6525completion tokens
and6524reasoning tokens; retain counters separately, without assuming additivity.
The archived raw API object, response-channel attribution and finish reason are
absent, so do not claim a particular API-channel fallback or provider stop cause.

The original parser marked it repaired and extracted a schema-description
fragment, not the SDS facts: Abbreviations is the string
`array of {Abbreviation, Meaning}` followed by other field-description text.
There are11stored schema errors (wrong array type and missing required keys).
Thus this is a genuine unusable generation/format failure, not merely a socket
connection error. A finite saved response with repetitive deliberation and a
long whitespace tail is evidence of degenerate/nonproductive output; it does
not by itself prove an infinitely continuing internal reasoning process.

Unaltered decoded raw text: selected_reasoning_response.raw.txt. Exact source
lines, counters, tail characterization and errors: degenerate_response.json.
Its source JSON and derived text each have SHA-256 integrity records.

## Retained failures and later successful replacements

Scoped inventory: tmp/v2has918JSONfiles and no Qwen record; tmp/v3has100Qwen run
reports and96Qwen response files. **66run reports retain332generic failure
entries across77distinct request keys.** These are entries across starts/retries,
not332independent documents or a controlled model failure rate. The files include
very fast failures as well as1200/1800-second failures; do not assert that every
entry has the same generation-related cause or exclude all transport/server
problems from the generic placeholders.

The96present response files are later retained outcomes (95parseok,1repaired).
A failure report's result_path can therefore now point to a later successful
replacement. The old run summaries retain the earlier placeholder independently;
opening only today's result JSON would hide those failed attempts. No retry or
replacement was performed by this audit.

**Four-section recollection:** all100Qwen run reports explicitly declare all16
sections. The persistent later retries cluster on11/12/15/16, matching the familiar
difficult subset. An isolated four-section-only job is not identified in these
folders. Do not write in the paper that the located run manifest contains only
four sections. Likewise, cot/zero-shot-cot are prompt strategies, not API
reasoning-effort labels.

## Chronology and effort attribution

-2026-11-17: earliest archived Qwen run and direct reasoning-like section16 failure.
-2026-11-18/19: recurring retained no-response records, including selected single
 section11failures on19November10:46and12:35.
-2026-11-19: exact low-attributed section11/PyMuPDF/cot result, archived
 previously with matching counters and user confirmation. Its source SHA-256
 remainsd8e97b1f9b092e435012a8952fe456eef8f2c516f77b0207f2e1e060108febfa.
-2026-11-19: earliest response in the separately archived tmp/v3-r0
 off/none comparison (96responses, all with stored reasoning_tokens0).

These times corroborate the user's development chronology **before the first
specifically archived low/off comparisons**. They do not prove the date of the
first-ever unarchived effort test. None of the196original Qwen response/run
JSONs serializes reasoning_effort or an equivalent explicit effort field.
Default/xhigh attribution for the earlier failures remains user-reported,
consistent with earlier journal metadata notes. The historicalV3baseline later
mixes outcomes from different settings; never label all96final responses xhigh
or low. The currently edited YAML is not proof of an earlier request parameter.

## Paper wording and scope

Suggested evidence-based wording:
"Early Abamectin development runs with V3 prompts exhibited repeated failures
to produce usable outputs. Retained run summaries record section-specific
non-responses after approximately1200–1800seconds. One archived Qwen3.8-27B
response contains6524reported reasoning tokens, repeated deliberation and a
11959-character whitespace tail without a schema-valid extraction. These
observations preceded the archived low/off comparisons and motivated explicit
reasoning-effort control and accuracy-based configuration selection."

If adding default/xhigh, qualify it as reported rather than logged for the
failing request. Do not name APITimeoutError/ReadTimeout, a backend exception,
or a causal high-versus-low effect that is not retained. The generic wrappers
cannot establish exclusion of technical causes for every timeout. The verified
Gemma low/32kduplicate-record loop remains a separate, stronger quantitative
repetition example; neither case establishes that low guarantees termination.

This supersedes earlier "raw trace not located" status for the Qwen generation
failure and missing concrete no-response locations. It refines the four-section
memory and preserves the remaining effort/exception-cause limits. Both journals
record the exact findings; no manuscript wording is changed automatically.

## Verification and preservation

Read-only audit.py inventories the requested directories, freezes196QwenJSONs,
332failure pointers/line locations, the known-low attribution and first-off
chronology marker. verify.py checks all copied bytes, error pointers/lines,
raw-text/counter/suffix facts, known-low hash and chronology. **1463original files
remain hash-identical**. No inference, rescoring, parser repair or original file
write. scan_inventory.json, run_inventory.json, response_inventory.json,
failure_entries.json/.csv, degenerate_response.json, verification.json and
protected_before.json provide durable audit references before tmp cleanup.
