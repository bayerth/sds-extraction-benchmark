"""Shared lifecycle logging with credentials excluded from parameter summaries."""
import inspect
import json
import logging
import time
from functools import wraps
from dataclasses import asdict
from urllib.parse import urlsplit, urlunsplit


def is_api_failure(result):
    """Use the same stored error marker for retries, reports, and evaluation."""
    status = result.get("parse_status") if isinstance(result, dict) else result.parse_status
    raw = result.get("raw_response") if isinstance(result, dict) else result.raw_response
    return status == "failed" and isinstance(raw, str) and raw.startswith("Error:")


def print_dry_run_result(result):
    """Display the complete result as formatted JSON without writing a file."""
    print(json.dumps(asdict(result), indent=2, ensure_ascii=False), flush=True)


def log_connection(logger, provider, local, options):
    """Display the actual endpoint without userinfo, query credentials, or fragments."""
    url = options.get("base_url") or options.get("host")
    if url:
        parts = urlsplit(str(url))
        url = urlunsplit((parts.scheme, parts.netloc.rsplit("@", 1)[-1], parts.path, "", ""))
    location = "local" if local and provider != "openrouter" else "remote"
    logger.info(f"Connection: provider={provider} location={location} url={url or 'provider default'}")


def safe_parameters(value, key=""):
    name = key.lower()
    if any(part in name for part in ("api_key", "token", "password", "secret", "authorization", "headers", "url", "host")):
        if name not in ("max_output_tokens", "prompt_tokens", "completion_tokens", "reasoning_tokens"):
            return "<redacted>" if value is not None else None
    if name in ("logger", "argv"):
        return "<omitted>"
    if isinstance(value, dict):
        return {k: safe_parameters(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [safe_parameters(item) for item in value]
    return value


def logged_operation(logger_getter):
    """Log actual exceptions with their traceback and re-raise unchanged."""
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            started = time.perf_counter()
            bound = inspect.signature(function).bind(*args, **kwargs)
            bound.apply_defaults()
            log = logger_getter(bound.arguments)
            log.info(f"Starting {function.__name__}: {safe_parameters(dict(bound.arguments))}")
            try:
                result = function(*args, **kwargs)
            except Exception:
                logger_getter(bound.arguments).exception(
                    f"{function.__name__} failed after {time.perf_counter() - started:,.2f}s")
                raise
            logger_getter(bound.arguments).info(
                f"{function.__name__} completed in {time.perf_counter() - started:,.2f}s")
            return result
        return wrapped
    return decorate


class ExtractionStats:
    def __init__(self):
        self.saved = self.skipped = self.failed = self.invalid = 0
        self.api_failed = 0
        self.prompt_tokens = self.completion_tokens = self.reasoning_tokens = 0
        self.model_seconds = 0.0
        self.schema_field_count = self.returned_field_count = self.populated_field_count = 0

    def record(self, result, logger, result_path=None):
        self.saved += 1
        self.failed += result.parse_status == "failed"
        self.api_failed += is_api_failure(result)
        self.invalid += bool(result.schema_errors)
        for name in ("prompt_tokens", "completion_tokens", "reasoning_tokens"):
            setattr(self, name, getattr(self, name) + (getattr(result, name) or 0))
        self.model_seconds += result.latency_s or 0
        for name in ("schema_field_count", "returned_field_count", "populated_field_count"):
            setattr(self, name, getattr(self, name) + getattr(result, name, 0))
        if result.parse_status == "failed" or result.schema_errors:
            # No exception was raised: show the call stack, not a fabricated traceback.
            logger.error(f"Invalid extraction: document={result.doc_id} section={result.section} "
                         f"parse={result.parse_status} schema_errors={result.schema_errors} "
                         f"result_path={result_path}\nraw_response={result.raw_response}",
                         stack_info=True)

    def report(self, logger):
        logger.info("Field correctness is evaluated against ground truth in run summaries "
                    "and evaluation reports.")
        level = logging.WARNING if self.failed or self.invalid else logging.INFO
        logger.log(level, f"Extraction totals: saved={self.saved:,} skipped={self.skipped:,} "
                   f"parse_failures={self.failed:,} api_failures={self.api_failed:,} schema_invalid={self.invalid:,} "
                   f"model_time={self.model_seconds:,.2f}s prompt_tokens={self.prompt_tokens:,} "
                   f"completion_tokens={self.completion_tokens:,} reasoning_tokens={self.reasoning_tokens:,} "
                   f"schema_fields={self.schema_field_count:,} returned_fields={self.returned_field_count:,} "
                   f"populated_fields={self.populated_field_count:,}")

    def as_dict(self):
        """Statistics for requests made in this run; skipped files are counted separately."""
        return dict(saved=self.saved, skipped=self.skipped, parse_failures=self.failed,
                    api_failures=self.api_failed, model_parse_failures=self.failed - self.api_failed,
                    schema_invalid=self.invalid,
                    model_time_s=self.model_seconds, prompt_tokens=self.prompt_tokens,
                    completion_tokens=self.completion_tokens, reasoning_tokens=self.reasoning_tokens,
                    schema_fields=self.schema_field_count, returned_fields=self.returned_field_count,
                    populated_fields=self.populated_field_count)
