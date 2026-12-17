# Qwen4 thematic R4 extension, 14 December 2026

The run started at 17:47:55 CET. The initial text and image requests on Roth acetone (DE_TRGS_510_Storage_class, ZS) each returned HTTP 200 from Darkbloom with zero reported reasoning tokens. The first pair cost USD 0.001200408. These are launch checks. Completion and scoring remain open.

## Design

10 SDS × 11 themes × two input modes × three prompting strategies. Each of the six cells contains 110 requests. Inputs use native PyMuPDF text or all pages as high-detail JPEGs at 150 dpi. The explicit zero-shot CoT prompt remains one of the three strategies alongside zero-shot and dynamic single-shot. Internal reasoning is disabled in all arms with `reasoning.effort=none`. Temperature 0, seed 42, maximum 32,768 completion tokens, system-v1 and no structured-output constraint. Generation uses R2-r2. Use R2-r5/v7 for later scoring.

[Offline preparation](qwen4_stage.py) verified the frozen project manifest and matched all 660 prompt hashes to the [Carbon ledger](carbon-results/cases.csv). The 380 overlapping staged message pairs were also compared directly, including page data. The [input index](../../real_runs/thematic-matrix-r4-20261213/qwen4-inputs/index.json) contains document and message SHA-256 digests and case-to-message mappings. Its SHA-256 is `ff137c8c19ef966dcbd4fe1cdd63a439df1b2be1e7850093fbb5bd7467c2076a`.

## Serving and accounting

- OpenRouter model `qwen/qwen4-35b-a3b`. [Endpoint metadata captured at 17:46 CET](qwen4-endpoints.json) lists Darkbloom, endpoint `darkbloom/int4`, INT4, identifier `qwen/qwen4-35b-a3b-20261203`. Both endpoint and quantization filters are enforced, with parameter support required and fallback disabled. Responses identify the provider. Quantization is documented from the catalog and routing constraints and has no independent hardware verification.
- Inference ceiling EUR 3.00 converted at the [14 December ECB reference rate](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/eurofxref-graph-usd.en.html) of USD 1.0754 per EUR, rounded down to USD 3.22. Price ceilings per million tokens are USD 0.024 input and USD 0.144 output, with zero per-request fee. USD 0.031 is reserved before each serial request, covering 1,048,576 input and 32,768 output tokens. Charges use reported usage.cost.
- [Worker](qwen4_run.py) holds an exclusive lock, records pending calls and saves [receipts](../../real_runs/thematic-matrix-r4-20261213/qwen4-openrouter/) atomically. An uncertain charge, unexpected provider, reported reasoning or failed request halts processing. Reconcile any unresolved marker before resuming. No scheduled restart.
- [Offline tests](test_qwen4_run.py) cover budget, duplicate prevention, uncertain calls, missing charges, provider mismatch and unexpected reasoning. All six passed before launch.

[Progress log](../../real_runs/thematic-matrix-r4-20261213/qwen4.log). Run this read-only check from the project root.

```sh
.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/qwen4_status.py
```

## 2026-12-14 — Darkbloom HTTP 429 recovery

After 38 verified responses (USD 0.025718712), Darkbloom's shared upstream pool rejected the Roth acetone image SS request for World_First_Aid_Measures. The original response contained HTTP 429, rate_limit_exceeded and a two-second retry recommendation. It contained no generation ID, choices or usage. [Archived rejection and marker](../../real_runs/thematic-matrix-r4-20261213/qwen4-openrouter/rate-limits/) are separate from accepted receipts. Keep this archive for budget reconciliation. The original traceback remains in the append-only log.

The updated worker retries only explicit Darkbloom HTTP 429 rate_limit_exceeded rejections without generation, usage or cost fields. It waits at least the provider delay or the backoff interval (15, 30, 60, 120, 240, 300 seconds), accounting for elapsed time since rejection. Six retries per case are allowed across restarts. Every rejected attempt retains a conservative USD 0.031 budget reserve because no cost was reported. Actual charges and holds are displayed separately. Unknown outcomes still halt the worker. Requests retain identical messages, model, route, sampling and reasoning settings.

Ten offline tests passed. A rehearsal on copies of all 39 original records selected the rejected image SS request as the first pending case and skipped all 38 prior successes.

The first retry at 2026-12-14 succeeded (HTTP 200, Darkbloom, zero reasoning tokens, USD 0.00094332). The 38 previous successes were skipped. At receipt 39 the reported total was USD 0.026662032, with a separate USD 0.031 reserve for the rejection.

## 2026-12-14 — Alternative Qwen4 provider permitted

The user permits an alternative OpenRouter provider for Qwen4 if needed. The active worker remains pinned to Darkbloom INT4. Case 40 succeeded after the recovered case 39. At the check, Darkbloom was the only listed INT4 endpoint. Keep a single quantization while the route works. No automatic provider change is enabled.

Chutes FP4 is a candidate if persistent errors block progress. A switch would introduce a second numerical format. Record the endpoint and quantization for affected cases and keep the original receipts, cumulative EUR 3 ceiling, previous holds and disabled reasoning. Recheck pricing and adjust the per-call reserve before using another route. [OpenRouter endpoints](https://openrouter.ai/api/v1/models/qwen/qwen4-35b-a3b/endpoints).

## 2026-12-14 — Darkbloom HTTP 502 recovery

After 74 successful responses (USD 0.050068152), request 75 for Linde carbon dioxide, identifiers, dynamic SS, page images returned an HTTP 502 error attributed to Darkbloom. The response contained no generation ID, choices, usage or cost. Upstream execution cannot be established. The [provider error archive](../../real_runs/thematic-matrix-r4-20261213/qwen4-openrouter/provider-errors/) preserves the original response and marker. Together with [two earlier 429s](../../real_runs/thematic-matrix-r4-20261213/qwen4-openrouter/rate-limits/), an additional USD 0.093 is held within the original USD 3.22 ceiling.

The serial worker now applies the existing bounded backoff to explicit Darkbloom HTTP 500, 502, 503 and 504 error responses with matching codes and no reported generation, result or billing fields. The earlier HTTP 429 handling remains. An interrupted request with no saved response still blocks automatic resubmission. Rejected attempts are excluded from the retained response count. Preserve both archives when reconciling the budget.

Darkbloom INT4 remains the sole route. The proposed alternate provider was excluded before restart. Thirteen offline tests passed, including repeated gateway errors, route enforcement, a generation ID preventing retry and cross-attempt accounting. A rehearsal on copies selected case 75 after skipping 74 accepted results.

Case 75 succeeded on the first retry at 2026-12-14 (HTTP 200, Darkbloom INT4, zero reasoning tokens, USD 0.000882168). The 74 prior successes were skipped. At receipt 75 the reported total was USD 0.050950320 plus a separate USD 0.093 budget hold for two HTTP 429 responses and one HTTP 502.

## 2026-12-14 — Chutes FP4 explicitly authorized as Qwen4 fallback

The user explicitly authorized Chutes FP4 as the alternate endpoint for this OpenRouter run. This supersedes the earlier restriction to Darkbloom alone. Darkbloom INT4 remains primary for every case. The standby process was armed at about 20:28 CET, waiting for the current worker's exclusive lock. At the launch check all 152 accepted responses were from Darkbloom, with no Chutes attempts.

A case becomes eligible after seven archived transient Darkbloom failures (original plus six retries). The standby takes the lock after the original worker exits and verifies the receipts before sending anything. Normal completion, unknown outcomes and budget stops do not authorize a provider change. Up to three attempts for the affected case use only chutes/fp4. The next case begins on darkbloom/int4. The original model, messages, reasoning effort none, seed, temperature and output cap are preserved. OpenRouter cannot select a third endpoint. The original USD 3.22 limit remains cumulative. Chutes price caps are USD 0.029 and 0.175 per million input and output tokens. The per-attempt reserve is USD 0.037 for Chutes and USD 0.031 for Darkbloom, including prior holds for archived errors.

On first use the worker creates provider-events.jsonl in the receipts directory. The request entry records time, case ID, primary and alternate routes and preceding HTTP status codes. The response entry records the reported provider, requested quantization, status, generation ID and reported cost where available. Each retained JSON receipt contains exact routing settings and a reference to the endpoint snapshot. The live status check groups accepted results by provider and quantization. Report any FP4 cases separately when analyzing serving differences. Quantization is based on the endpoint catalog and route constraint. Sixteen offline tests passed including simulated fallback, shared budget, return to primary and refusal to replay uncertain attempts.
