# Local Qwen4 overnight run

Main run started 14 December 2026 at 22:30:08 CET on LM Studio, after the last Gemma 31B image CoT arm completed at 22:20:36. This is a separate local replication of the [OpenRouter Qwen4 run](QWEN4.md).

## Progress

From the project root, run either command. The optional interval is in seconds. Ctrl+C stops the display only.

```sh
./qwen4-progress.sh
./qwen4-progress.sh --watch 30
```

[Progress reader](qwen4_progress.py), [local log](../../real_runs/thematic-matrix-r4-20261213/qwen4-local.log), [worker state](../../real_runs/thematic-matrix-r4-20261213/qwen4-local/state.json), [local receipts](../../real_runs/thematic-matrix-r4-20261213/qwen4-local/receipts/). The reader uses local receipt files and locks. It shows elapsed progress by arm and the intersection of case IDs. It estimates the end time from up to 60 recent intervals once at least 12 responses exist. This is an estimate based on observed activity. Counts do not indicate schema or extraction quality.

## Matched design

The [local worker](qwen4_local.py) reads exactly the same hash-checked system and user messages, images and case IDs as the hosted run. The [input index](../../real_runs/thematic-matrix-r4-20261213/qwen4-inputs/index.json) has SHA-256 ff137c8c19ef966dcbd4fe1cdd63a439df1b2be1e7850093fbb5bd7467c2076a. There are ten documents and eleven themes per arm, with ZS, dynamic SS and ZS+CoT on native text and all-page 150 dpi JPEGs, yielding 660 cases. The order follows the hosted worker.

Local model qwen4-35b-a3b, Unsloth GGUF Q4_K_S, llama.cpp. At launch LM Studio reported an existing instance with context 132096, flash attention and eight experts. Every accepted receipt stores the model metadata and loaded configuration. The request uses temperature 0, seed 42, max_tokens 32768, reasoning_effort none, no structured-output constraint. Explicit CoT prompt text remains in the CoT arm. Backend reasoning telemetry may be absent. Monitor returned content and reported reasoning fields. Keep requested settings distinct from measured behavior.

### Reasoning control and excluded pilot

The initial 22:27:08 image ZS pilot for Roth acetone storage class returned 129 reasoning tokens despite reasoning_effort none. This [excluded pilot](../../real_runs/thematic-matrix-r4-20261213/qwen4-local/unexpected.json) sits outside the accepted receipts. The native chat endpoint reported that this variant exposes no reasoning configuration. Two synthetic JSON checks with a closed empty thinking block produced zero reported reasoning tokens.

The main run adds an assistant prefill consisting of an opening think tag, two newlines, a closing think tag and two newlines. The exact string is saved as assistant_prefill in every receipt. The two original input messages remain untouched. This is a local chat-template intervention and an additional difference from the hosted run. The guard stops on positive reasoning counts, returned reasoning text or a new opening think tag in the completion.

For interim comparisons, pair local and hosted receipts on the exact case ID and input-index digest. Score with R2-r5/v7 and report mode, strategy, theme and document coverage. Separate any hosted Chutes FP4 responses from Darkbloom INT4. Local Q4_K_S, engine and API differences prevent attribution to hosting alone. A partial overnight sample follows document order.

## Connection recovery

The authenticated client only connects to 127.0.0.1:1234, ignores proxy settings and disallows redirects. It checks the Qwen4 instance before each generation. A fresh client retries the same case after 10, 20, 40, 80 and then 120 seconds. On persistent connection failures during model discovery it invokes the installed lms CLI to start the listener bound to loopback. Missing Qwen4 instances are loaded locally. Repeated inference errors can reload only Qwen4, excluding timeout-triggered reloads. A lost response can cause local recomputation. Successful receipts are saved atomically and skipped on resume. Model or reasoning mismatches stop the run for inspection. No local failure sends work to OpenRouter.

The worker uses two exclusive locks and macOS caffeinate -i. After an interruption, inspect the log and use the same command from the project root to resume.

```sh
/usr/bin/caffeinate -i .venv/bin/python -u paper_experiments/thematic_matrix_r4_20261213/qwen4_local.py run >> real_runs/thematic-matrix-r4-20261213/qwen4-local.log 2>&1
```

[Five offline tests](test_qwen4_local.py) cover disconnection, engine failure, timeout, model loading and unexpected model or reasoning output. Recovery tests use simulated failures to keep the live run intact.

Launch verification on Roth acetone storage class ZS, images 81.0 s (43746 input and 67 output tokens), text 12.6 s (14063 input and 67 output tokens). Both receipts reported zero reasoning tokens and matched the hosted input index. Neither is a quality score.

The user-provided LM Studio warning at 22:29:20 CET states that the loaded Qwen4 GGUF lacked custom reasoning fields for the native off setting. This preceded the 22:30:08 main run. The empty assistant prefill is a generation control. The first two accepted receipts each report zero reasoning tokens and no reasoning content. These observations do not verify a backend reasoning switch.
