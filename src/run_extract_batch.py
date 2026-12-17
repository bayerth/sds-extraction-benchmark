"""Extract all section results from a directory of SDS PDFs."""

import argparse
import datetime as dt
import logging
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
import yaml
from rwu_llmconnector import get_print_logger as get_console_logger

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import src.connectors.pdf_connector as pc
import src.sds_workflow as sw
from src.run_logging import ExtractionStats, log_connection, logged_operation, print_dry_run_result
from src.run_reporting import save_run_summary, run_configuration
from src.evaluation.field_evaluation import EVALUATION_POLICY, EVALUATION_POLICIES
from src.connectors.model_runtime import resolve_protocol, select_context_length

HERE = Path(__file__).resolve().parents[1]


def connection_options(provider, base_url=None, local=True):
    """Resolve credentials without sending local tokens to hosted providers."""
    if provider == "openrouter":
        url = base_url or os.getenv("OPENROUTER_BASE_URL")
        token = os.getenv("OPENROUTER_API_KEY")
        if not url:
            raise ValueError("Set OPENROUTER_BASE_URL in .env or provide --base-url.")
        if not token:
            raise ValueError("Set OPENROUTER_API_KEY in .env or the environment.")
        return {"base_url": url, "api_key": token}
    if provider == "ollama":
        return {"host": base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")}
    if not local and provider in ("openai", "lmstudio"):
        url = base_url or os.getenv("REMOTE_BASE_URL")
        token = os.getenv("REMOTE_TOKEN")
        if not url:
            raise ValueError("Set REMOTE_BASE_URL in .env or provide --base-url.")
        if not token:
            raise ValueError("Set REMOTE_TOKEN in .env or the environment.")
        return {"base_url": url, "api_key": token}
    if local:
        if provider not in ("openai", "lmstudio"):
            raise ValueError(
                    "Local LM Studio requires provider='openai' or 'lmstudio'; use --no-local for hosted providers."
                    )
        return {
                "base_url": base_url or os.getenv("LOCAL_BASE_URL") or "http://localhost:1234/v1",
                "api_key": os.getenv("LMSTUDIO_TOKEN") or "lm-studio",
                }
    token_names = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY",
                   "anthropic": "ANTHROPIC_API_KEY"}
    token_name = token_names[provider]
    token = os.getenv(token_name)
    if not token:
        raise ValueError(f"Set {token_name} in .env or the environment.")
    options = {"api_key": token}
    if base_url:
        options["base_url"] = base_url
    return options


@logged_operation(lambda args: args.get("logger") if args.get("logger") is not None else logging.getLogger(__name__))
def extract_batch(model, provider="openai", base_url=None, local=True,
                  mode="pymupdf", strategy="zero-shot", output_dir=HERE / "extraction_results",
                  sds_dir=HERE / "data" / "sds_paper", env_file=HERE / ".env",
                  schemas="all", repetitions=1, temperature=0.0, max_output_tokens=None,
                  schema_dir=sw.SCHEMA_DIR, example_dir=sw.EXAMPLE_DIR,
                  client_kwargs=None, documents=None, overwrite=True, sleep_between_calls=0,
                  logger=None, dry_run=False, retry=False, prompt_dir=sw.PROMPT_DIR,
                  retry_api_failures_only=False,
                  text_cache_dir=sw.TEXT_CACHE_DIR, example_files=None,
                  sds_example_dir=None,
                  ground_truth_example_dir=None, ground_truth_dir=HERE / "ground_truth",
                  prompt_layout=sw.PROMPT_LAYOUT, match_threshold=1.0, max_docs=None, structured_output=False,
                  evaluation_policy=EVALUATION_POLICY, reasoning=None, timeout=None, run_config=None,
                  protocol=None, context_length=None, context_length_few_shot=None, fixed_example_section=None
                  ):
    """Save sections under output_dir / sanitized_model / strategy / result.filename()."""
    configuration = {key: value for key, value in locals().items() if key not in ("logger", "run_config")}
    configuration = {**(run_config or {}), **configuration}
    sds_example_dir, ground_truth_example_dir = sw.example_directories(
            prompt_dir, sds_example_dir, ground_truth_example_dir, ground_truth_dir
            )
    configuration.update(sds_example_dir=sds_example_dir, ground_truth_example_dir=ground_truth_example_dir)
    logger = logger if logger is not None else logging.getLogger(__name__)
    if evaluation_policy not in EVALUATION_POLICIES or not 0 <= match_threshold <= 1:
        raise ValueError("Invalid evaluation policy or match_threshold")
    if evaluation_policy.startswith("record-aligned-") and match_threshold != 1.0:
        raise ValueError(
            "Record-aligned evaluation requires match_threshold=1.0; choose the legacy evaluation policy for fuzzy matching"
            )
    strategy = sw.STRATEGY_ALIASES.get(strategy, strategy)
    protocol = resolve_protocol(provider, protocol)
    if structured_output and protocol != "openai":
        raise ValueError("Structured output requires protocol=openai")
    requested_context = select_context_length(strategy, context_length, context_length_few_shot)
    if strategy not in sw.STRATEGIES:
        raise ValueError(f"strategy must be one of {sw.STRATEGIES}")
    if prompt_layout not in sw.PROMPT_LAYOUTS:
        raise ValueError(f"prompt_layout must be one of {sw.PROMPT_LAYOUTS}")
    if repetitions < 1:
        raise ValueError("repetitions must be at least 1")
    if max_docs is not None and max_docs < 1:
        raise ValueError("max_docs must be at least 1")
    available = sw.available_sections(schema_dir)
    if strategy == "few-fix-shot" and fixed_example_section not in available:
        raise ValueError("few-fix-shot requires fixed_example_section naming an available schema")
    if schemas == "all" or schemas == ["all"]:
        sections = available
    else:
        if not isinstance(schemas, (list, tuple)) or not schemas:
            raise ValueError("schemas must be 'all' or a non-empty list of schema names.")
        unknown = [name for name in schemas if name not in available]
        if unknown:
            raise ValueError(f"Unknown schemas: {unknown}. Available schemas: {available}")
        sections = list(dict.fromkeys(schemas))
    if not sections:
        raise ValueError("No schemas available.")
    load_dotenv(env_file, override=False)
    sds_dir = Path(sds_dir)
    if not sds_dir.is_dir():
        raise ValueError(f"SDS directory does not exist: {sds_dir}")
    pdfs = sorted(p for p in sds_dir.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    if documents:
        pdfs = [pdf for pdf in pdfs if pdf.stem in documents]
    if max_docs is not None:
        pdfs = pdfs[:max_docs]
    if not pdfs:
        logger.warning(f"No PDF files found in {sds_dir}")
        return []
    # Model IDs often contain slashes; keep the model in one safe directory component.
    model_dir = re.sub(r"[^A-Za-z0-9.\-]+", "--", model)
    if not model_dir or model_dir in (".", ".."):
        raise ValueError("Model must contain a valid name.")
    destination = Path(output_dir)
    if destination.name != model_dir:
        destination /= model_dir
    options = connection_options(provider, base_url, local)
    options.update(client_kwargs or {})
    if reasoning is not None:
        options["reasoning"] = reasoning
    if timeout is not None:
        options["timeout"] = timeout
    options.update(protocol=protocol, context_length=requested_context, manage_context=not dry_run)
    configuration.update(
        strategy=strategy, sections=sections, selected_documents=[pdf.stem for pdf in pdfs],
        prompt_dir=str(sw.resolve_prompt_dir(prompt_dir)), extraction_dir=str(output_dir)
        )
    log_connection(logger, provider, local, options)
    if strategy in sw.EXAMPLE_STRATEGIES:
        example_files = sw.check_example_targets(strategy, prompt_dir, example_files, pdfs)
        configuration.update(
            example_files=example_files,
            example_specs=sw.example_specs(strategy, prompt_dir, example_files)
            )
    client = pc.create_client(
            provider=provider, model=model, logger=logger,
            **options
            )
    configuration.update(protocol=protocol)
    configuration = run_configuration(
        configuration, provider, options,
        getattr(client, "runtime_info", None)
        )
    extractor = sw.SDSExtractor(
            client,
            provider=provider,
            mode=mode,
            strategy=strategy,
            exclude_example_docs={pdf.stem for pdf in pdfs},
            schema_dir=schema_dir,
            example_dir=example_dir,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            prompt_dir=prompt_dir,
            text_cache_dir=text_cache_dir, write_text_cache=not dry_run,
            logger=logger,
            prompt_layout=prompt_layout,
            example_files=example_files, sds_example_dir=sds_example_dir,
            fixed_example_section=fixed_example_section,
            ground_truth_example_dir=ground_truth_example_dir, ground_truth_dir=ground_truth_dir,
            structured_output=structured_output
            )
    saved = []
    if dry_run:
        result = extractor.extract_section(pdfs[0], sections[0], repetition=0)
        print_dry_run_result(result)
        logger.info(
            f"Dry run: one request, document={result.doc_id} section={result.section} "
            f"parse={result.parse_status} schema_errors={len(result.schema_errors):,} "
            f"model_time={result.latency_s:,.2f}s prompt_tokens={result.prompt_tokens:,} "
            f"completion_tokens={result.completion_tokens:,} "
            f"reasoning_tokens={result.reasoning_tokens:,}; nothing saved"
            )
        if result.parse_status == "failed" or result.schema_errors:
            logger.error(
                f"Dry-run extraction failed validation: {result.schema_errors}\n"
                f"raw_response={result.raw_response}", stack_info=True
                )
        return []
    stats = ExtractionStats()
    started_at = dt.datetime.now(dt.timezone.utc)
    selected_results = []
    completed = False
    logger.info(
        f"Batch workload: documents={len(pdfs):,} schemas={len(sections):,} "
        f"repetitions={repetitions:,} planned_requests={len(pdfs) * len(sections) * repetitions:,}"
        )
    try:
        for repetition in range(repetitions):
            for pdf in pdfs:
                for section in sections:
                    result = sw.ExtractionResult(pdf.stem, section, mode, strategy, provider, model, repetition)
                    result.protocol = protocol
                    result.fixed_example_section = fixed_example_section if strategy == "few-fix-shot" else None
                    if structured_output:
                        for key, value in extractor.output_metadata(section).items():
                            setattr(result, key, value)
                    result.prompt_layout = prompt_layout
                    result.prompt_variant = sw.prompt_variant(prompt_dir)
                    if strategy in sw.EXAMPLE_STRATEGIES:
                        result.example_files = list(example_files or [])
                    path = destination / strategy / result.filename()
                    if sw.should_skip_result(
                            path, overwrite=overwrite, retry=retry, logger=logger,
                            retry_api_failures_only=retry_api_failures_only
                            ):
                        stats.skipped += 1
                        selected_results.append((path, pdf, True, section))
                        logger.info(f"Skipping existing {path}")
                        continue
                    result = extractor.extract_section(pdf, section, repetition=repetition)
                    path = sw.save_result(result, destination)
                    saved.append(path)
                    selected_results.append((path, pdf, False, section))
                    stats.record(result, logger, result_path=path)
                    logger.info(f"Saved {path} (parse={result.parse_status})")
                    time.sleep(sleep_between_calls)
        completed = True
    finally:
        stats.report(logger)
        metadata = dict(
            model=model, config=configuration, provider=provider, protocol=protocol, mode=mode, strategy=strategy,
            documents=len(pdfs), sections=sections, repetitions=repetitions, max_docs=max_docs,
            planned_results=len(pdfs) * len(sections) * repetitions,
            prompt_variant=sw.prompt_variant(prompt_dir), prompt_layout=prompt_layout,
            example_files=example_files or [], structured_output=structured_output
            )
        metadata["fixed_example_section"] = fixed_example_section if strategy == "few-fix-shot" else None
        summary_path = save_run_summary(
            destination, metadata, stats, selected_results, started_at, completed,
            schema_dir=schema_dir, ground_truth_dir=ground_truth_dir,
            match_threshold=match_threshold, evaluation_policy=evaluation_policy
            )
        logger.info(f"Run summary saved: {summary_path}")
    return saved


@logged_operation(lambda args: logging.getLogger(__name__))
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "run":
        argv.pop(0)
    parser = argparse.ArgumentParser(description=__doc__, argument_default=argparse.SUPPRESS)
    parser.add_argument("--config", type=Path)
    parser.add_argument(
        "--prompts", dest="prompt_dir", type=Path,
        help="Prompt name in prompts/ (searched first), or a directory path"
        )
    parser.add_argument(
        "--schema-dir", type=Path,
        help="JSON schema directory (default: schemas_sections/)"
        )
    parser.add_argument("--prompt-layout", choices=sw.PROMPT_LAYOUTS)
    parser.add_argument("--text-cache-dir", type=Path)
    parser.add_argument("--example-files", nargs="+", help="Example PDF filenames in prompt order; overrides YAML")
    parser.add_argument(
        "--fixed-example-section",
        help="Example GT section for few-fix-shot, independent of target section"
        )
    parser.add_argument("--sds-example-dir", type=Path)
    parser.add_argument("--ground-truth-example-dir", type=Path)
    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        default="INFO"
        )
    parser.add_argument("--model")
    parser.add_argument("--provider", choices=("openai", "openrouter", "lmstudio", "ollama", "gemini", "anthropic"))
    parser.add_argument("--protocol", choices=("openai", "anthropic", "gemini", "ollama"))
    parser.add_argument("--context-length", type=int)
    parser.add_argument("--context-length-few-shot", type=int)
    parser.add_argument("--base-url")
    parser.add_argument(
        "--timeout",
        type=float,
        help="SDK read/write/pool timeout in seconds (default: 1200); overrides YAML"
        )
    parser.add_argument("--reasoning", help="Model-specific reasoning value, e.g. low, high, on or off; overrides YAML")
    parser.add_argument("--local", action=argparse.BooleanOptionalAction)
    parser.add_argument("--mode", choices=sw.MODES)
    parser.add_argument("--strategy", choices=(*sw.STRATEGIES, *sw.STRATEGY_ALIASES))
    parser.add_argument(
            "--schemas", nargs="+",
            help="all (default) or schema names without .json, separated by spaces"
            )
    for name in ("sds-dir", "output-dir", "env-file"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--repetitions", type=int)
    parser.add_argument(
        "--documents", nargs="+", metavar="DOC_ID",
        help="Select PDFs by filename stem (without .pdf); overrides YAML documents."
        )
    parser.add_argument(
        "--max-docs", type=int, metavar="N",
        help="Process at most N PDFs in filename order after document filtering (CLI only; N >= 1)."
        )
    parser.add_argument("--overwrite", action=argparse.BooleanOptionalAction)
    parser.add_argument(
        "--structured-output", action=argparse.BooleanOptionalAction,
        help="Use strict API JSON Schema output (OpenAI-compatible endpoints only)"
        )
    parser.add_argument("--evaluation-policy", choices=EVALUATION_POLICIES)
    parser.add_argument("--dry-run", action=argparse.BooleanOptionalAction)
    parser.add_argument("--retry", action=argparse.BooleanOptionalAction)
    parser.add_argument(
        "--retry-api-failures-only", action=argparse.BooleanOptionalAction,
        help="Retry stored connector API errors only; preserve parse and schema failures."
        )
    overrides = vars(parser.parse_args(argv))
    if "max_docs" in overrides and overrides["max_docs"] < 1:
        parser.error("--max-docs must be at least 1")
    logger = get_console_logger(__name__, level=overrides.pop("log_level"))
    overrides["logger"] = logger
    config_path = overrides.pop("config", None)
    if config_path is not None and not str(config_path).endswith(".yaml"):
        config_path = Path(str(config_path) + ".yaml")
    cfg = (yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}) if config_path else {}
    if cfg.get("scanned_variant"):
        parser.error("scanned_variant requires run_experiments.py")
    models = cfg.get("models", [])
    if "model" in overrides:
        models = [{"model": overrides["model"], "provider": overrides.get("provider", "openai")}]
    if not models:
        parser.error("Provide --model or --config with models.")
    shared = {key: cfg[key] for key in
              ("sds_dir", "output_dir", "env_file", "repetitions", "temperature", "schema_dir",
               "example_dir", "documents", "overwrite", "sleep_between_calls", "dry_run", "retry", "prompt_dir",
               "text_cache_dir", "retry_api_failures_only",
               "example_files", "sds_example_dir", "ground_truth_example_dir", "ground_truth_dir", "prompt_layout",
               "match_threshold", "structured_output", "evaluation_policy", "reasoning", "timeout",
               "protocol", "context_length", "context_length_few_shot", "fixed_example_section") if key in cfg}
    shared.update(cfg.get("connection", {}))
    if "extraction_dir" in cfg:
        shared["output_dir"] = cfg["extraction_dir"]
    shared["schemas"] = cfg.get("sections") or cfg.get("schemas", "all")
    for model in models:
        modes = [overrides["mode"]] if "mode" in overrides else model.get("modes", cfg.get("modes", ["pymupdf"]))
        strategies = [overrides["strategy"]] if "strategy" in overrides else cfg.get("strategies", ["zero-shot"])
        for mode in modes:
            for strategy in dict.fromkeys(sw.STRATEGY_ALIASES.get(s, s) for s in strategies):
                options = {**shared, "model": model["model"], "provider": model["provider"],
                           "mode": mode, "strategy": strategy,
                           "client_kwargs": dict(model.get("client_kwargs", {})),
                           **{key: model[key] for key in ("protocol", "context_length", "context_length_few_shot") if
                              key in model},
                           "max_output_tokens": model.get("max_output_tokens"), **overrides}
                options["run_config"] = {**cfg, "config_file": str(config_path) if config_path else None,
                                         "context_length": model.get("context_length", cfg.get("context_length"))}
                # Explicit connection overrides take precedence over SDK settings in YAML.
                options["strategy"] = sw.STRATEGY_ALIASES.get(options["strategy"], options["strategy"])
                if "base_url" in overrides:
                    options["client_kwargs"].pop("base_url", None)
                    options["client_kwargs"].pop("host", None)
                extract_batch(**options)
                if options.get("dry_run", False):
                    return


if __name__ == "__main__":
    main()
