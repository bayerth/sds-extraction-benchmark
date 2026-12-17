"""Experiment runner + evaluation for the SDS benchmark.

    python run_experiments.py run      --config config.example.yaml
    python run_experiments.py evaluate --config config.example.yaml   # re-evaluate stored raw outputs
    python run_experiments.py audit-sample --gt ground_truth --n 200 --out audit.csv
    python run_experiments.py audit-kappa  --audit audit.csv

Design (paper Sec. 3.4/3.5): models x modes x strategies x documents x sections,
each section extracted independently, field-level comparison against the
ground truth, metrics Accuracy, NF rate, FP rate (+ optional BERTScore), latency,
token cost.  Additions for review round 2 (reviewer #7, #3, #4):
  * all raw responses, prompts hashes, tokens and timings are stored (raw/)
  * field-level outcome table (fields.csv) -> per-section / per-field error analysis
  * present/absent proportions, precision/recall/F1, macro field-level accuracy
  * repetitions (variance across runs), bootstrap CIs over documents,
    exact McNemar tests between configurations with Holm correction
  * pricing table with date in the config; cost=None if no price (e.g. self-hosted Llama)
  * few-shot leakage check (examples must not come from evaluation docs)
  * optional "scanned" degraded copies of the PDFs (image-only)
  * ground-truth audit helpers (sample for a second annotator, Cohen's kappa)
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.metadata as md
import itertools
import json
import logging
import math
import platform
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from rwu_llmconnector import get_print_logger as get_console_logger

# BERTScore is optional; the other evaluation metrics work without it.
try:
    from bert_score import score
except ImportError:
    score = None

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import src.sds_workflow as wf
from src.experiment_protocol import run_protocol
from src.evaluation.field_evaluation import EVALUATION_POLICY, compare, exact_match, flatten, is_empty, load_gt, norm_text, schema_leaves, values_match
from src.evaluation.field_evaluation import (EVALUATION_POLICIES, DIAGNOSTIC_COUNTS,
    diagnostic_metrics, evaluate_fields)
from src.evaluation.fact_based import evaluate_fact_based, write_fact_based_reports, check_fact_policy_output
from src.evaluation.source_tables import SOURCE_TABLE_POLICY, SOURCE_TABLE_FACT_POLICY
from src.evaluation.source_tables_v7 import (SOURCE_TABLE_POLICY as EXTENDED_SOURCE_TABLE_POLICY,
    SOURCE_TABLE_FACT_POLICY as EXTENDED_SOURCE_TABLE_FACT_POLICY)
from src.evaluation.source_tables_v8 import (SOURCE_TABLE_POLICY as COMPLETE_SOURCE_TABLE_POLICY,
    SOURCE_TABLE_FACT_POLICY as COMPLETE_SOURCE_TABLE_FACT_POLICY)
from src.evaluation.fact_based import FACT_BASED_POLICY
from src.run_reporting import save_run_summary, run_configuration
from src.connectors.model_runtime import resolve_protocol, select_context_length
from src.structured_output import output_identity, raw_validation_statistics
from src.evaluation.comparison_reporting import write_comparison, write_runs_markdown
from src.connectors.pdf_connector import create_client, make_scanned_pdf
from src.run_extract_batch import connection_options
from src.run_logging import ExtractionStats, is_api_failure, log_connection, logged_operation, print_dry_run_result

logger = logging.getLogger(__name__)

# =========================================================================== matching
def metrics(counts, wrong_value_as="fp") -> dict[str, Any]:
    """Paper metrics + additional ones. ``wrong_value_as``: how WV enters NF/FP rate."""
    tp, tn, fn, fp, wv, pc = (counts.get(x, 0) for x in ("TP", "TN", "FN", "FP", "WV", "PC"))
    missing_empty = counts.get("missing_empty_fields", 0)
    n = tp + tn + fn + fp + wv + pc
    fp_eff = fp + (wv if wrong_value_as in ("fp", "both") else 0)
    fn_eff = fn + pc + (wv if wrong_value_as in ("fn", "both") else 0)
    div = lambda a, b: a / b if b else float("nan")
    prec, rec = div(tp, tp + fp + wv), div(tp, tp + fn + wv + pc)
    return {
        "evaluation_policy": counts.get("evaluation_policy", EVALUATION_POLICY),
        **diagnostic_metrics(counts), "n_fields": n, "TP": tp, "TN": tn, "FN": fn, "FP": fp, "WV": wv, "PC": pc,
        "missing_fields": counts.get("missing_fields", 0),
        "missing_empty_fields": missing_empty,
        "successful_fields": tp + tn,
        "unsuccessful_fields": fn + fp + wv + pc,
        "accuracy": div(tp + tn, n),
        "exact_matches": counts.get("exact_matches", 0),
        "exact_mismatches": n - counts.get("exact_matches", 0),
        "exact_match": div(counts.get("exact_matches", 0), n),
        "nf_rate": div(fn_eff, tp + fn_eff),
        "fp_rate": div(fp_eff, fp_eff + tn),
        "precision": prec, "recall": rec,
        # A wrong non-empty value is both an incorrect prediction and a missed correct value.
        "f1": div(2 * tp, 2 * tp + fp + fn + pc + 2 * wv),
        "present_share": div(tp + fn + wv + pc - missing_empty, n),  # gt fields with a value
        "absent_share": div(tn + fp + missing_empty, n),  # gt fields without a value
        "accuracy_present_only": div(tp, tp + fn + wv + pc - missing_empty),
    }


# =========================================================================== statistics
def bootstrap_ci(values, n_boot=2000, alpha=0.05, seed=0):
    vals = [v for v in values if v == v]
    if len(vals) < 2:
        return (float("nan"), float("nan"))
    rnd = random.Random(seed)
    means = sorted(statistics.fmean(rnd.choices(vals, k=len(vals))) for _ in range(n_boot))
    return means[int(alpha / 2 * n_boot)], means[int((1 - alpha / 2) * n_boot) - 1]


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value from discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def holm(pvals):
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj, running = [0.0] * len(pvals), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


# =========================================================================== config
def load_config(path=None):
    if path is not None and not str(path).endswith(".yaml"):
        path = str(path) + ".yaml"
    cfg = (yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}) if path else {}
    cfg.setdefault("repetitions", 1)
    cfg.setdefault("match_threshold", 1.0)
    cfg.setdefault("evaluation_policy", EVALUATION_POLICY)
    cfg.setdefault("wrong_value_as", "fp")
    cfg.setdefault("output_dir", "evaluation_results")
    cfg.setdefault("extraction_dir", "extraction_results")
    cfg.setdefault("schema_dir", str(wf.SCHEMA_DIR))
    cfg.setdefault("example_dir", str(wf.EXAMPLE_DIR))
    cfg.setdefault("text_cache_dir", str(wf.TEXT_CACHE_DIR))
    cfg.setdefault("ground_truth_dir", "ground_truth")
    cfg.setdefault("pricing", {})
    cfg.setdefault("dry_run", False)
    cfg.setdefault("retry", False)
    cfg.setdefault("retry_api_failures_only", False)
    return cfg


def documents(cfg):
    d = Path(cfg["sds_dir"])
    docs = sorted(d.glob("*.pdf"))
    if cfg.get("documents"):
        docs = [p for p in docs if p.stem in set(cfg["documents"])]
    return docs


def configurations(cfg):
    """Expand model x mode x strategy; models may restrict their modes (e.g. Llama text-only)."""
    for m in cfg["models"]:
        for mode in m.get("modes", cfg.get("modes", wf.LEGACY_MODES)):
            for strat in dict.fromkeys(wf.STRATEGY_ALIASES.get(s, s) for s in cfg.get("strategies", wf.DEFAULT_STRATEGIES)):
                yield m, mode, strat


# =========================================================================== run
@logged_operation(lambda args: logger)
def run(cfg):
    with run_protocol(cfg):
        if cfg.get("versioned_evaluation", False):
            stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
            cfg = {**cfg, "output_dir": str(Path(cfg['output_dir']) / stamp)}
        return _run(cfg)


def _run(cfg):
    # Record message placement because it changes the experimental conditions.
    cfg = {**cfg, "prompt_layout": cfg.get("prompt_layout", wf.PROMPT_LAYOUT),
           "structured_output": cfg.get("structured_output", False)}
    example_sds, example_gt = wf.example_directories(cfg.get("prompt_dir", wf.PROMPT_DIR),
        cfg.get("sds_example_dir"), cfg.get("ground_truth_example_dir"), cfg["ground_truth_dir"])
    cfg.update(sds_example_dir=str(example_sds), ground_truth_example_dir=str(example_gt))
    out = Path(cfg["extraction_dir"])
    dry_run = cfg.get("dry_run", False)
    if not dry_run:
        out.mkdir(parents=True, exist_ok=True)
    docs = documents(cfg)
    if cfg.get("scanned_variant") and not dry_run:  # dry runs use the first original PDF
        sdir = out / "scanned_pdfs"
        sdir.mkdir(exist_ok=True)
        docs += [Path(make_scanned_pdf(p, sdir / f"{p.stem}__scanned.pdf",
                                       dpi=cfg.get("scanned_dpi", 100))) for p in docs]
    # Treat scanned copies as the same source document to prevent example leakage.
    doc_ids = {p.stem.replace("__scanned", "") for p in docs}
    sections = cfg.get("sections") or wf.available_sections(cfg["schema_dir"])
    if not dry_run:
        (out / "config_used.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
        (out / "environment.json").write_text(json.dumps(environment(), indent=2))

    matrix = list(configurations(cfg))
    for _, _, strategy in matrix:
        if strategy in wf.EXAMPLE_STRATEGIES:
            wf.check_example_targets(strategy, cfg.get("prompt_dir", wf.PROMPT_DIR),
                                     cfg.get("example_files"), docs)
    model_runs = {}
    started_at = dt.datetime.now(dt.timezone.utc)
    completed = False
    logger.info(f"Experiment workload: documents={len(docs):,} schemas={len(sections):,} "
                f"configurations={len(matrix):,} repetitions={cfg['repetitions']:,}")
    try:
        for mcfg, mode, strat in matrix:
            model_dir = re.sub(r"[^A-Za-z0-9.\-]+", "--", mcfg["model"])
            if not model_dir or model_dir in (".", ".."):
                raise ValueError("Model must contain a valid name.")
            raw = out if out.name == model_dir else out / model_dir
            if not dry_run and raw not in model_runs:
                selected_configs = [(model, selected_mode, strategy) for model, selected_mode, strategy in matrix
                                    if model["model"] == mcfg["model"]]
                metadata = dict(model=mcfg["model"], config={**cfg, "settings_scope": "current_invocation",
                                "selected_documents": [pdf.stem for pdf in docs], "sections": sections,
                                "request_configurations": []}, provider=mcfg["provider"], documents=len(docs),
                                sections=sections, repetitions=cfg["repetitions"],
                                modes=list(dict.fromkeys(item[1] for item in selected_configs)),
                                strategies=list(dict.fromkeys(item[2] for item in selected_configs)),
                                planned_results=len(docs) * len(sections) * cfg["repetitions"] * len(selected_configs),
                                prompt_variant=wf.prompt_variant(cfg.get("prompt_dir", wf.PROMPT_DIR)),
                                prompt_layout=cfg["prompt_layout"], example_files=cfg.get("example_files") or [],
                                structured_output=cfg["structured_output"])
                model_runs[raw] = dict(metadata=metadata, stats=ExtractionStats(), selected_results=[])
            context = model_runs.get(raw)
            extra = dict(mcfg.get("client_kwargs", {}))
            if cfg.get("reasoning") is not None:
                extra["reasoning"] = cfg["reasoning"]
            if cfg.get("timeout") is not None:
                extra["timeout"] = cfg["timeout"]
            protocol = resolve_protocol(mcfg["provider"], mcfg.get("protocol", cfg.get("protocol")))
            if strat == "few-fix-shot" and cfg.get("fixed_example_section") not in wf.available_sections(cfg["schema_dir"]):
                raise ValueError("few-fix-shot requires fixed_example_section naming an available schema")
            if cfg["structured_output"] and protocol != "openai":
                raise ValueError("Structured output requires protocol=openai")
            requested_context = select_context_length(strat, mcfg.get("context_length", cfg.get("context_length")),
                mcfg.get("context_length_few_shot", cfg.get("context_length_few_shot")))
            extra.update(protocol=protocol, context_length=requested_context, manage_context=not dry_run)
            # Resolve secrets only at request time; do not write .env tokens into config_used.yaml.
            if "connection" in cfg or mcfg["provider"] == "openrouter":
                extra.update(connection_options(mcfg["provider"], **cfg.get("connection", {})))
            log_connection(logger, mcfg["provider"], cfg.get("connection", {}).get("local", False), extra)
            client = create_client(mcfg["provider"], mcfg["model"], logger=extra.get("logger", logger),
                                   **{key: value for key, value in extra.items() if key != "logger"})
            if context is not None:
                effective = run_configuration({"model": mcfg["model"], "provider": mcfg["provider"],
                    "mode": mode, "strategy": strat, "temperature": cfg.get("temperature", 0.0),
                    "max_output_tokens": mcfg.get("max_output_tokens"),
                    "context_length": mcfg.get("context_length", cfg.get("context_length")),
                    "context_length_few_shot": mcfg.get("context_length_few_shot", cfg.get("context_length_few_shot")),
                    "fixed_example_section": cfg.get("fixed_example_section") if strat == "few-fix-shot" else None,
                    "example_specs": wf.example_specs(strat, cfg.get("prompt_dir", wf.PROMPT_DIR), cfg.get("example_files")) if strat in wf.EXAMPLE_STRATEGIES else [],
                    "prompt_dir": str(wf.resolve_prompt_dir(cfg.get("prompt_dir", wf.PROMPT_DIR))),
                    "prompt_layout": cfg["prompt_layout"], "structured_output": cfg["structured_output"]},
                    mcfg["provider"], extra, getattr(client, "runtime_info", None))
                context["metadata"]["config"]["request_configurations"].append(effective)
            ex = wf.SDSExtractor(client, mcfg["provider"], mode, strat,
                                 schema_dir=cfg["schema_dir"], example_dir=cfg["example_dir"],
                                 exclude_example_docs=doc_ids, temperature=cfg.get("temperature", 0.0),
                                 max_output_tokens=mcfg.get("max_output_tokens"), logger=logger,
                                 prompt_dir=cfg.get("prompt_dir", wf.PROMPT_DIR),
                                 text_cache_dir=cfg.get("text_cache_dir", wf.TEXT_CACHE_DIR),
                                 write_text_cache=not dry_run,
                                 ascii_normalize=cfg.get("ascii_normalize", True),
                                 example_files=cfg.get("example_files"),
                                 fixed_example_section=cfg.get("fixed_example_section"),
                                 sds_example_dir=cfg.get("sds_example_dir"),
                                 ground_truth_example_dir=cfg.get("ground_truth_example_dir"),
                                 ground_truth_dir=cfg["ground_truth_dir"], prompt_layout=cfg["prompt_layout"],
                                 structured_output=cfg["structured_output"])
            for rep in range(cfg["repetitions"]):
                for pdf in docs:
                    for sec in sections:
                        res = wf.ExtractionResult(pdf.stem, sec, mode, strat, mcfg["provider"],
                                                  mcfg["model"], rep)
                        res.protocol = protocol
                        res.fixed_example_section = cfg.get("fixed_example_section") if strat == "few-fix-shot" else None
                        if cfg["structured_output"]:
                            for key, value in ex.output_metadata(sec).items():
                                setattr(res, key, value)
                        res.prompt_layout = cfg["prompt_layout"]
                        res.prompt_variant = wf.prompt_variant(cfg.get("prompt_dir", wf.PROMPT_DIR))
                        if strat in wf.EXAMPLE_STRATEGIES:
                            res.example_files = wf.strategy_example_files(strat, cfg.get("prompt_dir", wf.PROMPT_DIR), cfg.get("example_files"))
                        # Resume interrupted experiments without repeating completed API calls.
                        if not dry_run and wf.should_skip_result(
                                raw / res.strategy / res.filename(), overwrite=cfg.get("overwrite", False),
                                retry=cfg.get("retry", False), logger=logger,
                                retry_api_failures_only=cfg.get("retry_api_failures_only", False)):
                            stored = json.loads((raw / res.strategy / res.filename()).read_text())
                            expected = wf.postprocessing_policy(cfg.get("ascii_normalize", True))
                            if "ascii_normalize" in cfg and stored.get("data") is not None and stored.get("postprocessing_policy") != expected:
                                raise ValueError("Stored processing policy differs; use a new extraction directory")
                            context["stats"].skipped += 1
                            context["selected_results"].append((raw / res.strategy / res.filename(), pdf, True, sec))
                            logger.info(f"Skipping existing {raw / res.strategy / res.filename()}")
                            continue
                        res = ex.extract_section(pdf, sec, doc_id=pdf.stem, repetition=rep)
                        if dry_run:
                            print_dry_run_result(res)
                            logger.info(f"Dry run: one request, document={res.doc_id} section={res.section} "
                                        f"parse={res.parse_status} schema_errors={len(res.schema_errors):,} "
                                        f"model_time={res.latency_s:,.2f}s prompt_tokens={res.prompt_tokens:,} "
                                        f"completion_tokens={res.completion_tokens:,} "
                                        f"reasoning_tokens={res.reasoning_tokens:,}; nothing saved")
                            if res.parse_status == "failed" or res.schema_errors:
                                logger.error(f"Dry-run extraction failed validation: {res.schema_errors}\n"
                                             f"raw_response={res.raw_response}", stack_info=True)
                            return
                        path = wf.save_result(res, raw)
                        context["selected_results"].append((path, pdf, False, sec))
                        context["stats"].record(res, logger, result_path=path)
                        logger.info(f"[{mcfg['model']}|{mode}|{strat}|r{rep:,}] {pdf.stem}/{sec}: "
                                    f"{res.parse_status}, {res.latency_s:,.1f}s")
                        if cfg.get("stop_on_api_failure", False) and is_api_failure(vars(res)):
                            raise RuntimeError("API failure saved; repeat the same command to resume missing/API-failed cases")
                        time.sleep(cfg.get("sleep_between_calls", 0))
        completed = True
    finally:
        for destination, context in model_runs.items():
            context["stats"].report(logger)
            summary_path = save_run_summary(destination, context["metadata"], context["stats"],
                context["selected_results"], started_at, completed, schema_dir=cfg["schema_dir"],
                ground_truth_dir=cfg["ground_truth_dir"], match_threshold=cfg["match_threshold"],
                evaluation_policy=cfg.get("evaluation_policy", EVALUATION_POLICY))
            logger.info(f"Run summary saved: {summary_path}")
    if dry_run:
        logger.warning("Dry run: no request made because no document/schema combination was available")
        return
    evaluate(cfg)


def environment():
    pk = {}
    for name in ("rwu-llmconnector", "pymupdf", "pymupdf4llm", "docling", "docling-core", "docling-parse", "openai", "google-genai",
                 "ollama", "anthropic", "jsonschema"):
        try:
            pk[name] = md.version(name)
        except md.PackageNotFoundError:
            pass
    return {"python": sys.version, "platform": platform.platform(), "packages": pk,
            "date": time.strftime("%Y-%m-%d %H:%M:%S %z")}


# =========================================================================== evaluate
def cost(model, p_tok, c_tok, pricing):
    pr = pricing.get(model)
    if not pr or pr.get("input") is None:
        return None
    return p_tok / 1e6 * pr["input"] + c_tok / 1e6 * pr["output"]


def write_csv(path, rows):
    if not rows:
        # An empty subset must not retain a report from an earlier evaluation.
        Path(path).unlink(missing_ok=True)
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def write_evaluation_reports(destination, fields, runs, summaries, wrong_value_as):
    destination.mkdir(parents=True, exist_ok=True)
    write_csv(destination / "fields.csv", fields)
    write_csv(destination / "runs.csv", runs)
    write_runs_markdown(destination / "runs.md", runs)
    write_csv(destination / "summary.csv", summaries)
    write_csv(destination / "summary_by_section.csv", group_metrics(fields, ("config", "section"), wrong_value_as, runs=runs))
    write_csv(destination / "summary_by_field.csv", group_metrics(fields, ("config", "section", "field"), wrong_value_as))
    write_csv(destination / "pairwise_mcnemar.csv", pairwise(fields))
    (destination / "summary.json").write_text(json.dumps(summaries, indent=2, default=str), encoding="utf-8")


def remove_obsolete_api_reports(destination):
    """Remove only generated field reports from the superseded API-only view."""
    for name in ("fields.csv", "runs.csv", "summary.csv", "summary_by_section.csv", "summary_by_field.csv",
                 "pairwise_mcnemar.csv", "summary.json"):
        (destination / name).unlink(missing_ok=True)
    if destination.is_dir() and not any(destination.iterdir()):
        destination.rmdir()


@logged_operation(lambda args: logger)
def evaluate(cfg):
    # Reuse saved responses so evaluation does not trigger new model requests.
    out = Path(cfg["output_dir"])
    policy = cfg.get("evaluation_policy", EVALUATION_POLICY)
    fact_policy = (COMPLETE_SOURCE_TABLE_FACT_POLICY if policy == COMPLETE_SOURCE_TABLE_POLICY
                   else EXTENDED_SOURCE_TABLE_FACT_POLICY if policy == EXTENDED_SOURCE_TABLE_POLICY
                   else SOURCE_TABLE_FACT_POLICY if policy == SOURCE_TABLE_POLICY else FACT_BASED_POLICY)
    check_fact_policy_output(out, fact_policy)
    if policy not in EVALUATION_POLICIES or (policy.startswith("record-aligned-") and cfg["match_threshold"] != 1.0):
        raise ValueError("Select a supported evaluation policy; record-aligned evaluation requires --match-threshold 1.0")
    # Refuse cross-policy overwrites before creating or deleting any reports.
    for existing in out.rglob("evaluation_comparison.json") if out.exists() else []:
        previous = json.loads(existing.read_text()).get("evaluation_policy")
        if previous != policy:
            raise ValueError(f"{existing} uses {previous}; choose a fresh --output-dir for {policy}")
    for existing in out.rglob("runs.csv") if out.exists() else []:
        with existing.open(newline="", encoding="utf-8") as source:
            if any(row.get("evaluation_policy") != policy for row in csv.DictReader(source)):
                raise ValueError(f"{existing} uses another/unknown policy; choose a fresh --output-dir")
    # Covers flat batch output, model/strategy directories, and experiment raw/ directories.
    roots = [Path(cfg.get("extraction_dir", "extraction_results")),
             *(Path(path) for path in cfg.get("extra_raw_dirs", []))]
    raw_files = sorted({path.resolve() for root in roots for path in root.rglob("*.json")})
    allowed = {(model["provider"], model["model"], mode, strategy)
               for model, mode, strategy in configurations(cfg)} if cfg.get("models") else None
    if allowed is not None:
        # Old local runs stored provider=openai before the provider/protocol split.
        allowed |= {("openai", model, mode, strategy) for provider, model, mode, strategy in allowed
                    if provider == "lmstudio"}
    thr, wva = cfg["match_threshold"], cfg["wrong_value_as"]
    field_rows, run_rows, request_rows, missing_gt = [], [], [], set()
    record_rows, misplaced_rows = [], []
    fact_based_runs, fact_based_facts = [], []
    for f in raw_files:
        r = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(r, dict) or not {"section", "doc_id", "model", "data"} <= r.keys():
            # Ignore summary files and plain JSON exports without extraction metadata.
            continue
        if allowed is not None and (r.get("provider"), r["model"], r["mode"], r["strategy"]) not in allowed:
            continue
        protocol = r.get("protocol") or resolve_protocol(r.get("provider", "openai"))
        matching_models = [model for model in cfg.get("models", []) if model["model"] == r["model"]]
        if matching_models and not any(protocol == resolve_protocol(model["provider"],
                model.get("protocol", cfg.get("protocol"))) for model in matching_models):
            continue
        filter_provider = ("lmstudio" if r.get("provider") == "openai" and
                           cfg.get("evaluation_filters", {}).get("provider") == ["lmstudio"] else r.get("provider"))
        if any((filter_provider if key == "provider" else r.get(key)) not in values
               for key, values in cfg.get("evaluation_filters", {}).items()):
            continue
        if cfg.get("sections") and r["section"] not in cfg["sections"]:
            continue
        if r.get("strategy") in wf.EXAMPLE_STRATEGIES and r.get("example_files", []) != wf.strategy_example_files(r["strategy"], cfg.get("prompt_dir", wf.PROMPT_DIR), cfg.get("example_files")):
            continue
        if r.get("strategy") == "few-fix-shot" and r.get("fixed_example_section") != cfg.get("fixed_example_section"):
            continue
        if cfg.get("documents") and r["doc_id"].replace("__scanned", "") not in cfg["documents"]:
            continue
        prompt_layout = r.get("prompt_layout", "user-legacy")
        if cfg.get("prompt_layout") and prompt_layout != cfg["prompt_layout"]:
            continue
        variant = r.get("prompt_variant", "baseline")
        if cfg.get("prompt_dir") not in (None, "all") and variant != wf.prompt_variant(cfg["prompt_dir"]):
            continue
        if "structured_output" in cfg and r.get("structured_output", False) != cfg["structured_output"]:
            continue
        output_mode = output_identity(r)
        output_meta = dict(output_mode=output_mode, structured_output=r.get("structured_output", False),
                           fixed_example_section=r.get("fixed_example_section"),
                           schema_sha256=r.get("schema_sha256", ""))
        raw_meta = {key: r.get(key) for key in ("raw_json_valid", "raw_schema_valid", "finish_reason", "refusal", "response_source")}
        api_failure = is_api_failure(r)
        schema_failure = not api_failure and bool(r.get("schema_errors"))
        gt = load_gt(cfg["ground_truth_dir"], r["doc_id"], r["section"])
        request_rows.append(dict(model=r["model"], strategy=r["strategy"], mode=r["mode"],
            doc_id=r["doc_id"], sds=f"{r['doc_id']}.pdf", section=r["section"], repetition=r["repetition"],
            prompt_layout=prompt_layout, prompt_variant=variant, **output_meta, **raw_meta,
            api_failure=api_failure, schema_failure=schema_failure, schema_errors=r.get("schema_errors", []),
            has_ground_truth=gt is not None, result_path=str(f),
            raw_response=r.get("raw_response", "") if api_failure or schema_failure else ""))
        if api_failure:
            continue
        if gt is None:
            missing_gt.add((r["doc_id"], r["section"]))
            continue
        try:
            schema = wf.load_schema(r["section"], cfg["schema_dir"])
        except FileNotFoundError:
            schema = None
        if r.get("structured_output") and isinstance(r.get("response_format"), dict):
            schema = r["response_format"].get("json_schema", {}).get("schema", schema)
        # Older results put instructions in the user message; never pool them with new runs.
        cfg_id = f"{r['model']}|{r['mode']}|{r['strategy']}|{prompt_layout}|{variant}"
        if r.get("fixed_example_section"):
            cfg_id += f"|fixed-example:{r['fixed_example_section']}"
        if protocol != resolve_protocol(r.get("provider", "openai")):
            cfg_id += f"|protocol:{protocol}"
        if r.get("structured_output"):
            cfg_id += "|" + output_mode
        prediction = r["data"]
        evaluated = evaluate_fields(prediction, gt, schema, thr, policy)
        counts = dict(evaluated.counts, evaluation_policy=policy)
        request_rows[-1].update({name: counts.get(name, 0) for name in DIAGNOSTIC_COUNTS})
        diagnostic_info = dict(config=cfg_id, model=r["model"], mode=r["mode"], strategy=r["strategy"],
            section=r["section"], doc_id=r["doc_id"], repetition=r["repetition"], result_path=str(f),
            evaluation_policy=policy)
        fact_result = (evaluate_fact_based(prediction, gt, policy=fact_policy)
                       if policy in (SOURCE_TABLE_POLICY, EXTENDED_SOURCE_TABLE_POLICY, COMPLETE_SOURCE_TABLE_POLICY) else evaluate_fact_based(prediction, gt))
        fact_based_runs.append(dict(diagnostic_info, prompt_variant=variant,
            prompt_layout=prompt_layout, output_mode=output_mode, protocol=protocol,
            fixed_example_section=r.get("fixed_example_section"), schema_sha256=r.get("schema_sha256", ""),
            **{key: value for key, value in fact_result.items() if key != "details"}))
        fact_based_facts.extend(dict(diagnostic_info, fact_based_policy=fact_result["fact_based_policy"],
                                    **detail) for detail in fact_result["details"])
        record_rows.extend(dict(diagnostic_info, **record) for record in evaluated.records)
        misplaced_rows.extend(dict(diagnostic_info, **item) for item in evaluated.misplaced_candidates)
        for item in evaluated.fields:
            fld, o, g, p = (item[name] for name in ("field", "outcome", "gt", "pred"))
            field_rows.append({"config": cfg_id, "model": r["model"], "mode": r["mode"],
                               "strategy": r["strategy"], "prompt_layout": prompt_layout,
                               "prompt_variant": variant, **output_meta, "api_failure": False, "schema_failure": schema_failure,
                               "doc_id": r["doc_id"],
                               "section": r["section"], "repetition": r["repetition"],
                               "field": fld, "outcome": o, "correct": int(o in ("TP", "TN")),
                               **{key: item[key] for key in ("exact_match", "missing_field", "missing_empty_field", "prediction_field", "reference_field", "fact_tp", "fact_fp", "fact_fn") if key in item},
                               "evaluation_policy": policy,
                               "gt": json.dumps(g, ensure_ascii=False),
                               "pred": json.dumps(p, ensure_ascii=False)})
        m = metrics(counts, wva)
        run_rows.append({"config": cfg_id, "model": r["model"], "mode": r["mode"],
                         "strategy": r["strategy"], "prompt_layout": prompt_layout,
                         "prompt_variant": variant, **output_meta, **raw_meta, "api_failure": False, "schema_failure": schema_failure,
                         "doc_id": r["doc_id"], "section": r["section"],
                         "repetition": r["repetition"], "parse_status": r["parse_status"],
                         "schema_errors": len(r["schema_errors"]),
                         "prompt_tokens": r["prompt_tokens"],
                         "completion_tokens": r["completion_tokens"],
                         "latency_s": r["latency_s"],
                         "cost_usd": cost(r["model"], r["prompt_tokens"], r["completion_tokens"],
                                          cfg["pricing"]),
                         **m})
    if missing_gt:
        logger.warning(f"No ground truth for {len(missing_gt):,} doc/section pairs, e.g. "
                       f"{sorted(missing_gt)[:3]}")
    if not request_rows:
        logger.info("Nothing to evaluate")
        return
    logger.info(f"Evaluating {len(run_rows):,} of {len(request_rows):,} stored section results against ground truth")
    if cfg.get("bertscore"):
        add_bertscore(field_rows, run_rows)
    destinations = {}
    grouped_requests = defaultdict(list)
    for row in request_rows:
        grouped_requests[(row["model"], row["strategy"])].append(row)
    for (model, strategy), requests in sorted(grouped_requests.items()):
        model_dir = re.sub(r"[^A-Za-z0-9.\-]+", "--", model)
        if not model_dir or model_dir in (".", ".."):
            raise ValueError("Model must contain a valid name.")
        if strategy not in (*wf.STRATEGIES, *wf.STRATEGY_ALIASES):
            raise ValueError(f"strategy must be one of {wf.STRATEGIES}")
        destination = (out if out.name == model_dir else out / model_dir) / strategy
        destination.mkdir(parents=True, exist_ok=True)
        destinations[(model, strategy)] = destination
        remove_obsolete_api_reports(destination / "api_failures")
        failures = [row for row in requests if row["api_failure"]]
        schema_failures = [row for row in requests if row["schema_failure"]]
        non_api_results = len(requests) - len(failures)
        request_stats = dict(selected_requests=len(requests),
            requests_with_ground_truth=sum(row["has_ground_truth"] for row in requests),
            requests_without_ground_truth=sum(not row["has_ground_truth"] for row in requests),
            api_failures=len(failures), api_failure_rate=len(failures) / len(requests),
            non_api_results=non_api_results, scored_requests=sum(row["has_ground_truth"] and not row["api_failure"]
                                                               for row in requests),
            schema_failures=len(schema_failures),
            schema_failure_rate=len(schema_failures) / non_api_results if non_api_results else None,
            api_failure_requests=failures, schema_failure_requests=schema_failures)
        (destination / "request_statistics.json").write_text(
            json.dumps(request_stats, indent=2, ensure_ascii=False), encoding="utf-8")
        write_csv(destination / "api_failure_requests.csv", failures)
        write_csv(destination / "schema_failure_requests.csv", schema_failures)
    remove_obsolete_api_reports(out / "api_failures")
    scopes = (
        ("without_schema_failures", "", "Without schema failures (API failures excluded)", False),
        ("schema_failures", "schema_failures", "Schema failures only (API failures excluded)", True),
        ("total", "total", "Total (all fields, API failures excluded)", None),
    )
    total_summaries = []
    for step, (scope, subdirectory, title, schema_filter) in enumerate(scopes, 1):
        fields = [row for row in field_rows if schema_filter is None or row["schema_failure"] == schema_filter]
        runs = [row for row in run_rows if schema_filter is None or row["schema_failure"] == schema_filter]
        summaries = [dict(scope=scope, **row) for row in summarize(fields, runs, cfg)]
        if scope == "total":
            total_summaries = summaries
        for (model, strategy), destination in destinations.items():
            target = destination / subdirectory
            selected_fields = [row for row in fields if row["model"] == model and row["strategy"] == strategy]
            selected_runs = [row for row in runs if row["model"] == model and row["strategy"] == strategy]
            selected_summaries = [row for row in summaries if row["model"] == model and row["strategy"] == strategy]
            write_evaluation_reports(target, selected_fields, selected_runs, selected_summaries, wva)
        if len(destinations) > 1:
            comparison_dir = out / subdirectory
            comparison_dir.mkdir(parents=True, exist_ok=True)
            write_csv(comparison_dir / "pairwise_mcnemar.csv", pairwise(fields))
        logger.info(f"Evaluation {step}/3: {title}; results={len(runs):,} fields={len(fields):,}")
        logger.info(f"Field evaluation [{scope}]: successful={sum(r['successful_fields'] for r in runs):,} "
                    f"unsuccessful={sum(r['unsuccessful_fields'] for r in runs):,} "
                    f"exact_matches={sum(r['exact_matches'] for r in runs):,} "
                    f"exact_mismatches={sum(r['exact_mismatches'] for r in runs):,}")
        if summaries:
            print_table(summaries)
        else:
            logger.info("No results with ground truth in this scope; summary is empty")
    write_comparison(request_rows, field_rows, out, thr, runs=run_rows, policy=policy)
    write_csv(out / "records.csv", record_rows)
    write_csv(out / "misplaced_candidates.csv", misplaced_rows)
    write_csv(out / "runs.csv", run_rows)
    write_runs_markdown(out / "runs.md", run_rows)
    write_fact_based_reports(out, fact_based_runs, fact_based_facts, policy=fact_policy)
    logger.info(f"Comparison reports: {out / 'evaluation_comparison.md'} and {out / 'evaluation_comparison.json'}")
    logger.info(f"Evaluation totals: results={len(run_rows):,} fields={len(field_rows):,} "
                f"configurations={len(total_summaries):,} missing_references={len(missing_gt):,} "
                f"api_failures_skipped={sum(row['api_failure'] for row in request_rows):,} "
                f"prompt_tokens={sum(r['prompt_tokens'] or 0 for r in run_rows):,} "
                f"completion_tokens={sum(r['completion_tokens'] or 0 for r in run_rows):,} output={out}")


def group_metrics(field_rows, keys, wva, *, runs=None):
    g = defaultdict(lambda: defaultdict(int))
    for r in field_rows:
        g[tuple(r[k] for k in keys)][r["outcome"]] += 1
        g[tuple(r[k] for k in keys)]["exact_matches"] += r["exact_match"]
        g[tuple(r[k] for k in keys)]["missing_fields"] += r.get("missing_field", 0)
        g[tuple(r[k] for k in keys)]["missing_empty_fields"] += r.get("missing_empty_field", 0)
        g[tuple(r[k] for k in keys)]["evaluation_policy"] = r.get("evaluation_policy", EVALUATION_POLICY)
        for name in ("fact_tp", "fact_fp", "fact_fn"):
            g[tuple(r[k] for k in keys)][name] += r.get(name, 0)
    for r in runs or []:
        for name in DIAGNOSTIC_COUNTS:
            if name not in ("fact_tp", "fact_fp", "fact_fn"):
                g[tuple(r[k] for k in keys)][name] += r.get(name, 0)
    return [{**dict(zip(keys, k)), **metrics(c, wva)} for k, c in sorted(g.items())]


def summarize(field_rows, run_rows, cfg):
    wva = cfg["wrong_value_as"]
    out = []
    by_cfg = defaultdict(list)
    for r in run_rows:
        by_cfg[r["config"]].append(r)
    for c, runs in sorted(by_cfg.items()):
        counts = defaultdict(int)
        for r in runs:
            for o in ("TP", "TN", "FN", "FP", "WV", "PC", "exact_matches", "missing_fields", "missing_empty_fields", *DIAGNOSTIC_COUNTS):
                counts[o] += r.get(o, 0)
        counts["evaluation_policy"] = runs[0].get("evaluation_policy", EVALUATION_POLICY)
        m = metrics(counts, wva)
        # paper: metrics per section, averaged across documents -> per-document accuracy
        per_doc = defaultdict(lambda: defaultdict(int))
        for r in runs:
            for o in ("TP", "TN", "FN", "FP", "WV", "PC"):
                per_doc[(r["doc_id"], r["repetition"])][o] += r[o]
        doc_acc = defaultdict(list)
        for (d, rep), cc in per_doc.items():
            doc_acc[d].append(metrics(cc, wva)["accuracy"])
        doc_means = [statistics.fmean(v) for v in doc_acc.values()]
        rep_acc = defaultdict(lambda: defaultdict(int))
        for r in runs:
            for o in ("TP", "TN", "FN", "FP", "WV", "PC"):
                rep_acc[r["repetition"]][o] += r[o]
        reps = [metrics(cc, wva)["accuracy"] for cc in rep_acc.values()]
        lo, hi = bootstrap_ci(doc_means, seed=cfg.get("seed", 0))
        # macro field-level accuracy (each schema field weighted equally)
        fld = defaultdict(list)
        for fr in field_rows:
            if fr["config"] == c:
                fld[(fr["section"], fr["field"])].append(fr["correct"])
        macro = statistics.fmean(statistics.fmean(v) for v in fld.values()) if fld else float("nan")
        costs = [r["cost_usd"] for r in runs if r["cost_usd"] is not None]
        n_docs = len({r["doc_id"] for r in runs})
        n_reps = len(rep_acc)
        lat_doc = defaultdict(float)
        for r in runs:
            lat_doc[(r["doc_id"], r["repetition"])] += r["latency_s"]
        out.append({
            "config": c, "model": runs[0]["model"], "mode": runs[0]["mode"],
            "strategy": runs[0]["strategy"], "n_docs": n_docs, "n_repetitions": n_reps,
            "n_results": len(runs),
            "schema_failure_rate": sum(r["schema_errors"] > 0 for r in runs) / len(runs),
            "prompt_layout": runs[0]["prompt_layout"],
            "prompt_variant": runs[0]["prompt_variant"],
            "output_mode": runs[0].get("output_mode", "prompt"),
            "structured_output": runs[0].get("structured_output", False),
            "schema_sha256": runs[0].get("schema_sha256", ""),
            **raw_validation_statistics(runs), **m,
            "accuracy_doc_mean": statistics.fmean(doc_means),
            "accuracy_ci95_low": lo, "accuracy_ci95_high": hi,
            "accuracy_rep_std": statistics.stdev(reps) if len(reps) > 1 else 0.0,
            "macro_field_accuracy": macro,
            "parse_failures": sum(r["parse_status"] == "failed" for r in runs),
            "schema_invalid_runs": sum(r["schema_errors"] > 0 for r in runs),
            "latency_per_doc_s": statistics.fmean(lat_doc.values()),
            "prompt_tokens": sum(r["prompt_tokens"] for r in runs),
            "completion_tokens": sum(r["completion_tokens"] for r in runs),
            "cost_usd_total": sum(costs) if len(costs) == len(runs) else None,
            "cost_usd_per_doc": (sum(costs) / (n_docs * n_reps)) if len(costs) == len(runs) else None,
            "bertscore_f1": statistics.fmean(r["bertscore_f1"] for r in runs if "bertscore_f1" in r)
            if any("bertscore_f1" in r for r in runs) else None,
        })
    return out


def pairwise(field_rows):
    """Exact McNemar test on paired field outcomes (same doc/section/field/repetition)."""
    by = defaultdict(dict)
    for r in field_rows:
        if "[extra:" in r["field"] or "#invalid" in r["field"]:
            continue
        by[r["config"]][(r["doc_id"], r["section"], r["field"], r["repetition"])] = r["correct"]
    rows = []
    for a, b in itertools.combinations(sorted(by), 2):
        common = by[a].keys() & by[b].keys()
        n10 = sum(1 for k in common if by[a][k] and not by[b][k])
        n01 = sum(1 for k in common if not by[a][k] and by[b][k])
        rows.append({"config_a": a, "config_b": b, "n_paired": len(common),
                     "a_only_correct": n10, "b_only_correct": n01,
                     "p_mcnemar": mcnemar_exact(n10, n01)})
    for r, p in zip(rows, holm([r["p_mcnemar"] for r in rows])):
        r["p_holm"] = p
    return rows


def add_bertscore(field_rows, run_rows):
    """Optional BERTScore F1 over filled gt/pred string pairs (requires bert-score)."""
    if score is None:
        raise ImportError("BERTScore requires the optional dependency: uv sync --extra bertscore")
    pairs = [(i, r) for i, r in enumerate(field_rows) if r["outcome"] in ("TP", "WV", "PC")]
    if not pairs:
        return
    cands = [json.loads(r["pred"]) for _, r in pairs]
    refs = [json.loads(r["gt"]) for _, r in pairs]
    to_s = lambda v: "; ".join(map(str, v)) if isinstance(v, list) else str(v)
    _, _, f1 = score([to_s(c) for c in cands], [to_s(x) for x in refs], lang="en", verbose=False)
    agg = defaultdict(list)
    for (i, r), s in zip(pairs, f1.tolist()):
        r["bertscore_f1"] = s
        agg[(r["config"], r["doc_id"], r["section"], r["repetition"])].append(s)
    for r in run_rows:
        v = agg.get((r["config"], r["doc_id"], r["section"], r["repetition"]))
        if v:
            r["bertscore_f1"] = statistics.fmean(v)


def print_table(summ):
    headers = ("config", "acc", "95%CI", "NF", "FP", "F1", "missing", "s/doc", "$/doc")
    rows = [(
        s["config"], f"{s['accuracy']:.3f}",
        f"[{s['accuracy_ci95_low']:.3f},{s['accuracy_ci95_high']:.3f}]",
        f"{s['nf_rate']:.3f}", f"{s['fp_rate']:.3f}", f"{s['f1']:.3f}",
        str(s.get("missing_fields", 0)), f"{s['latency_per_doc_s']:,.1f}",
        f"{s['cost_usd_per_doc']:,.3f}" if s["cost_usd_per_doc"] is not None else "n/a",
    ) for s in summ]
    widths = [max(len(header), max((len(row[i]) for row in rows), default=0))
              for i, header in enumerate(headers)]
    print()
    print("  ".join(f"{header:<{width}}" if i == 0 else f"{header:>{width}}"
                    for i, (header, width) in enumerate(zip(headers, widths))))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(f"{value:<{width}}" if i == 0 else f"{value:>{width}}"
                        for i, (value, width) in enumerate(zip(row, widths))))


# =========================================================================== GT audit
def audit_sample(gt_dir, n, out, seed=0):
    """Random sample of GT fields for independent re-transcription by a second annotator."""
    rows = []
    for p in sorted(Path(gt_dir).glob("*/*.json")):
        for fld, v in flatten(json.loads(p.read_text(encoding="utf-8"))).items():
            rows.append({"doc_id": p.parent.name, "section": p.stem, "field": fld,
                         "annotator_1": json.dumps(v, ensure_ascii=False), "annotator_2": ""})
    random.Random(seed).shuffle(rows)
    write_csv(out, rows[:n])
    logger.info(f"{min(n, len(rows)):,} of {len(rows):,} GT fields -> {out} (fill column annotator_2)")


def audit_kappa(path, threshold=1.0):
    """Agreement between annotator_1 and annotator_2 (raw agreement + Cohen's kappa on
    present/absent, plus value agreement on fields both marked present)."""
    # Preserve the separately defined annotator-agreement helper and its fuzzy option.
    from src.evaluation.legacy_field_evaluation import is_empty, values_match
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    rows = [r for r in rows if r["annotator_2"].strip()]
    a = [not is_empty(json.loads(r["annotator_1"])) for r in rows]
    b = [not is_empty(json.loads(r["annotator_2"])) for r in rows]
    n = len(rows)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    both = [r for r, x, y in zip(rows, a, b) if x and y]
    val = sum(values_match(json.loads(r["annotator_2"]), json.loads(r["annotator_1"]), threshold)
              for r in both) / len(both) if both else float("nan")
    full = sum((not x and not y) or (x and y and values_match(json.loads(r["annotator_2"]),
               json.loads(r["annotator_1"]), threshold)) for r, x, y in zip(rows, a, b)) / n
    print(json.dumps({"n": n, "presence_agreement": po, "presence_cohens_kappa": kappa,
                      "value_agreement_on_present": val, "overall_agreement": full}, indent=2))


# =========================================================================== CLI
def config_from_args(args):
    """Merge explicit CLI options over YAML; keep credentials out of the configuration."""
    cfg = load_config(args.config)
    cfg["config_file"] = str(args.config) if args.config else None
    options = vars(args)
    for key in ("sds_dir", "output_dir", "extraction_dir", "ground_truth_dir", "schema_dir", "example_dir",
                "repetitions", "temperature", "match_threshold", "wrong_value_as", "bertscore",
                "scanned_variant", "scanned_dpi", "sleep_between_calls", "seed", "overwrite",
                "documents", "extra_raw_dirs", "dry_run", "retry", "prompt_dir", "text_cache_dir", "retry_api_failures_only",
                "prompt_layout", "structured_output", "evaluation_policy", "reasoning", "timeout",
                "example_files", "sds_example_dir", "ground_truth_example_dir", "protocol",
                "context_length", "context_length_few_shot", "fixed_example_section", "ascii_normalize"):
        if options.get(key) is not None:
            cfg[key] = options[key]
    if args.mode:
        cfg["modes"] = args.mode
        for model in cfg.get("models", []):
            model.pop("modes", None)
    if args.strategy:
        args.strategy = list(dict.fromkeys(wf.STRATEGY_ALIASES.get(s, s) for s in args.strategy))
        cfg["strategies"] = args.strategy
    if args.cmd == "evaluate":
        cfg["evaluation_filters"] = {key: values for key, values in
                                     (("model", args.model), ("mode", args.mode),
                                      ("strategy", args.strategy),
                                      ("provider", [args.provider] if args.provider else None)) if values}
    if not args.config:
        cfg.setdefault("modes", ["pymupdf"])
        cfg.setdefault("strategies", ["zero-shot"])
        cfg.setdefault("sds_dir", str(wf.HERE / "data" / "sds_paper"))
    available = wf.available_sections(cfg["schema_dir"])
    if args.schemas is not None:
        cfg["sections"] = available if args.schemas == ["all"] else args.schemas
    sections = cfg.get("sections")
    if sections and any(section not in available for section in sections):
        raise ValueError(f"Unknown schemas; available schemas: {available}")
    if args.model:
        cfg["models"] = [{"model": model, "provider": args.provider or "openai"}
                         for model in args.model]
    elif args.provider:
        for model in cfg.get("models", []):
            model["provider"] = args.provider
    if args.max_output_tokens is not None:
        for model in cfg.get("models", []):
            model["max_output_tokens"] = args.max_output_tokens
    for name in ("protocol", "context_length", "context_length_few_shot"):
        if options.get(name) is not None:
            for model in cfg.get("models", []):
                model[name] = options[name]
    if args.cmd == "run" and not cfg.get("models"):
        raise ValueError("Provide --model or a YAML configuration containing models.")
    layouts = wf.PROMPT_LAYOUTS if args.cmd == "run" else (*wf.PROMPT_LAYOUTS, "user-legacy")
    if cfg.get("prompt_layout") is not None and cfg["prompt_layout"] not in layouts:
        raise ValueError(f"prompt_layout must be one of {layouts}")
    if cfg["repetitions"] < 1:
        raise ValueError("--repetitions must be at least 1.")
    if not 0 <= cfg["match_threshold"] <= 1:
        raise ValueError("--match-threshold must be between 0 and 1.")
    if cfg["evaluation_policy"] not in EVALUATION_POLICIES:
        raise ValueError(f"evaluation_policy must be one of {EVALUATION_POLICIES}")
    if cfg["evaluation_policy"].startswith("record-aligned-") and cfg["match_threshold"] != 1.0:
        raise ValueError("The current record-aligned policy requires --match-threshold 1.0; fuzzy matching is legacy-only")
    if args.pricing_file:
        cfg["pricing"] = yaml.safe_load(Path(args.pricing_file).read_text(encoding="utf-8")) or {}
    if args.pricing_date:
        cfg["pricing_date"] = args.pricing_date
    if not args.config or args.local is not None or args.base_url is not None:
        connection = dict(cfg.get("connection", {}))
        connection.setdefault("local", True)
        connection.setdefault("base_url", None)
        if args.base_url is not None:
            connection["base_url"] = args.base_url
        if args.local is not None:
            connection["local"] = args.local
        cfg["connection"] = connection
    load_dotenv(args.env_file or wf.HERE / ".env", override=False)
    return cfg


@logged_operation(lambda args: logger)
def main(argv=None):
    global logger
    argv = list(sys.argv[1:] if argv is None else argv)
    # Like run_extract_batch, direct options start extraction; subcommands remain supported.
    if argv and argv[0].startswith("-") and argv[0] not in ("-h", "--help"):
        argv.insert(0, "run")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("run", "evaluate"):
        s = sub.add_parser(c)
        s.add_argument("--log-level", type=str.upper, choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"), default="INFO")
        s.add_argument("--config", help="Optional YAML configuration; CLI options take precedence")
        s.add_argument("--prompts", dest="prompt_dir",
                       help="Prompt name in prompts/ (searched first), or path; evaluate also accepts all")
        s.add_argument("--prompt-layout", choices=wf.PROMPT_LAYOUTS if c == "run" else (*wf.PROMPT_LAYOUTS, "user-legacy"))
        s.add_argument("--text-cache-dir")
        s.add_argument("--example-files", nargs="+", help="Example PDF filenames in prompt order; overrides YAML")
        s.add_argument("--fixed-example-section", help="Example GT section for few-fix-shot, independent of target section")
        s.add_argument("--sds-example-dir")
        s.add_argument("--ground-truth-example-dir")
        s.add_argument("--model", nargs="+", help="One or more model IDs")
        s.add_argument("--provider", choices=("openai", "openrouter", "lmstudio", "ollama", "gemini", "anthropic"))
        s.add_argument("--protocol", choices=("openai", "anthropic", "gemini", "ollama"))
        s.add_argument("--context-length", type=int)
        s.add_argument("--context-length-few-shot", type=int)
        s.add_argument("--base-url")
        s.add_argument("--timeout", type=float, help="SDK read/write/pool timeout in seconds (default: 1200); overrides YAML")
        s.add_argument("--reasoning", help="Model-specific reasoning value, e.g. low, high, on or off; overrides YAML")
        s.add_argument("--local", action=argparse.BooleanOptionalAction, default=None)
        s.add_argument("--mode", nargs="+", choices=wf.MODES)
        s.add_argument("--strategy", nargs="+", choices=(*wf.STRATEGIES, *wf.STRATEGY_ALIASES))
        s.add_argument("--schemas", nargs="+", help="all (default) or schema names without .json")
        s.add_argument("--env-file")
        s.add_argument("--output-dir", help="Evaluation report root (default: evaluation_results)")
        s.add_argument("--extraction-dir", help="Extraction result root (default: extraction_results)")
        s.add_argument("--schema-dir", help="JSON schema directory (default: schemas_sections/); overrides YAML schema_dir")
        for name in ("sds-dir", "ground-truth-dir", "example-dir"):
            s.add_argument(f"--{name}")
        for name in ("repetitions", "scanned-dpi", "seed", "max-output-tokens"):
            s.add_argument(f"--{name}", type=int)
        for name in ("temperature", "match-threshold", "sleep-between-calls"):
            s.add_argument(f"--{name}", type=float)
        s.add_argument("--wrong-value-as", choices=("fp", "fn", "both"))
        s.add_argument("--evaluation-policy", choices=EVALUATION_POLICIES,
                       help="Versioned scoring policy (default: record-aligned-sentence-presence-v4)")
        for name in ("bertscore", "scanned-variant", "overwrite", "dry-run", "retry", "retry-api-failures-only", "structured-output", "ascii-normalize"):
            s.add_argument(f"--{name}", action=argparse.BooleanOptionalAction, default=None)
        s.add_argument("--documents", nargs="+")
        s.add_argument("--extra-raw-dirs", nargs="+")
        s.add_argument("--pricing-file", help="YAML mapping model IDs to input/output USD per million tokens")
        s.add_argument("--pricing-date")
    s = sub.add_parser("audit-sample")
    s.add_argument("--log-level", type=str.upper, choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"), default="INFO")
    s.add_argument("--gt", default="ground_truth")
    s.add_argument("--n", type=int, default=200)
    s.add_argument("--out", default="audit.csv")
    s = sub.add_parser("audit-kappa")
    s.add_argument("--log-level", type=str.upper, choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"), default="INFO")
    s.add_argument("--audit", required=True)
    s.add_argument("--threshold", type=float, default=1.0)
    a = ap.parse_args(argv)
    logger = get_console_logger(__name__, level=a.log_level)
    if a.cmd == "run":
        try:
            cfg = config_from_args(a)
        except ValueError as error:
            logger.exception("Invalid experiment configuration")
            ap.error(str(error))
        run(cfg)
    elif a.cmd == "evaluate":
        try:
            cfg = config_from_args(a)
        except ValueError as error:
            logger.exception("Invalid evaluation configuration")
            ap.error(str(error))
        if cfg.get("dry_run"):
            ap.error("--dry-run is only supported for extraction (run), not evaluate")
        evaluate(cfg)
    elif a.cmd == "audit-sample":
        audit_sample(a.gt, a.n, a.out)
    else:
        audit_kappa(a.audit, a.threshold)


if __name__ == "__main__":
    main()
