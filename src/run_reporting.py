"""Timestamped model-level run summaries shared by both extraction runners."""

import datetime as dt
import json
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import src.sds_workflow as wf
from src.evaluation.field_evaluation import (EVALUATION_POLICY, DIAGNOSTIC_COUNTS,
    diagnostic_metrics, evaluate_fields, load_gt)
from src.run_logging import is_api_failure


def sanitize_config(value, key=""):
    """Make configuration JSON-safe without persisting credentials."""
    name = key.lower()
    if any(part in name for part in ("password", "secret", "api_key", "authorization", "headers", "credential")) or (
            "token" in name and not name.endswith("_tokens")):
        return "<redacted>" if value is not None else None
    if name in ("logger", "argv"):
        return "<omitted>"
    if name.endswith("url") or name == "host":
        if value is None:
            return None
        parts = urlsplit(str(value))
        return urlunsplit((parts.scheme, parts.netloc.rsplit("@", 1)[-1], parts.path, "", ""))
    if isinstance(value, dict):
        return {str(k): sanitize_config(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [sanitize_config(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return f"<{type(value).__name__}>"


def run_configuration(configuration, provider, options, runtime_info=None):
    """Snapshot merged settings; distinguish configured context from SDK settings."""
    from src.connectors.pdf_connector import request_timeout
    from src.connectors.model_runtime import resolve_protocol

    config = dict(configuration)
    config["settings_scope"] = "current_invocation"
    config["client_kwargs"] = dict(options)
    config["protocol"] = resolve_protocol(provider, options.get("protocol") or config.get("protocol"))
    reasoning = options.get("reasoning")
    config["reasoning"] = ("on" if reasoning else "off") if isinstance(reasoning, bool) else reasoning
    config.setdefault("context_length", None)
    config["context_length_requested"] = options.get("context_length", config.get("context_length"))
    if config["protocol"] == "openai" or provider == "lmstudio":
        timeout = request_timeout(options.get("timeout"))
        config["timeout"] = timeout.read
        config["sdk_settings"] = dict(timeout=dict(connect=timeout.connect, read=timeout.read,
                                                  write=timeout.write, pool=timeout.pool), max_retries=0)
        if config["protocol"] == "openai":
            config["request_seed"] = 42
        config["context_length_applied_to_request"] = False
    if isinstance(runtime_info, dict):
        config["model_runtime"] = runtime_info
        config["context_length_loaded"] = runtime_info.get("context_length_loaded")
    return sanitize_config(config)


def _empty_statistics():
    return dict(results=0, successful_results=0, unsuccessful_results=0, reused_results=0,
                api_failures=0, parse_failures=0, model_parse_failures=0, schema_invalid=0, schema_failures=0,
                unreadable_results=0, prompt_tokens=0, completion_tokens=0, reasoning_tokens=0,
                model_time_s=0.0, schema_fields=0, returned_fields=0, populated_fields=0,
                evaluated_results=0, results_without_ground_truth=0, n_fields=0,
                successful_fields=0, unsuccessful_fields=0, exact_matches=0, exact_mismatches=0,
                TP=0, TN=0, FN=0, FP=0, WV=0, PC=0, missing_fields=0, missing_empty_fields=0,
                raw_checked_results=0, raw_json_valid_results=0, raw_schema_valid_results=0,
                **dict.fromkeys(DIAGNOSTIC_COUNTS, 0))


def _field_statistics(result, ground_truth, schema, threshold, policy=EVALUATION_POLICY):
    """Use the evaluation's Total scope: include schema errors, exclude API errors."""
    if ground_truth is None or is_api_failure(result):
        return {}
    counts = evaluate_fields(result.get("data"), ground_truth, schema, threshold, policy).counts
    total = sum(counts[name] for name in ("TP", "TN", "FN", "FP", "WV", "PC"))
    return dict(counts, n_fields=total, evaluated_results=1,
                successful_fields=counts["TP"] + counts["TN"],
                unsuccessful_fields=counts["FN"] + counts["FP"] + counts["WV"] + counts["PC"],
                exact_mismatches=total - counts["exact_matches"])


def save_run_summary(destination, metadata, stats, selected_results, started_at, completed,
                     *, schema_dir=wf.SCHEMA_DIR, ground_truth_dir=wf.HERE / "ground_truth",
                     match_threshold=1.0, evaluation_policy=EVALUATION_POLICY):
    """Summarize exactly the results visited in this run, including reused files."""
    api_failures, schema_failures, unreadable_results = [], [], []
    example_provenance = []
    totals = _empty_statistics()
    sections = {section: _empty_statistics() for section in metadata["sections"]}
    documents, section_documents, api_documents = set(), {section: set() for section in sections}, set()
    section_api_documents = {section: set() for section in sections}
    schemas = {}
    for section in sections:
        try:
            schemas[section] = wf.load_schema(section, schema_dir)
        except FileNotFoundError:
            schemas[section] = None
    ground_truths = {}
    for path, pdf, reused, section in selected_results:
        row = dict(results=1, reused_results=int(reused))
        documents.add(pdf.name)
        section_documents[section].add(pdf.name)
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(result, dict):
                raise ValueError("Expected an extraction result object")
        except (OSError, ValueError) as error:
            unreadable_results.append(dict(result_path=str(path.resolve()), error=str(error)))
            row.update(unreadable_results=1, unsuccessful_results=1)
        else:
            if result.get("example_sources"):
                example_provenance.append(dict(result_path=str(path.resolve()), section=section,
                                               examples=result["example_sources"]))
            api_failure = is_api_failure(result)
            parse_failure = result.get("parse_status") == "failed"
            schema_failure = bool(result.get("schema_errors"))
            success = not parse_failure and not schema_failure
            row.update(successful_results=int(success), unsuccessful_results=int(not success),
                       api_failures=int(api_failure), parse_failures=int(parse_failure),
                       model_parse_failures=int(parse_failure and not api_failure),
                       schema_invalid=int(schema_failure), schema_failures=int(schema_failure and not api_failure))
            for name in ("prompt_tokens", "completion_tokens", "reasoning_tokens"):
                row[name] = result.get(name) or 0
            row["model_time_s"] = result.get("latency_s") or 0
            for name in ("schema", "returned", "populated"):
                row[f"{name}_fields"] = result.get(f"{name}_field_count") or 0
            details = dict(doc_id=result["doc_id"], sds=pdf.name, section=section,
                           mode=result.get("mode"), strategy=result.get("strategy"),
                           repetition=result.get("repetition", 0), result_path=str(path.resolve()),
                           reused=reused, raw_response=result.get("raw_response", ""))
            if api_failure:
                api_failures.append(details)
                api_documents.add(pdf.name)
                section_api_documents[section].add(pdf.name)
            elif schema_failure:
                schema_failures.append(dict(details, schema_errors=result["schema_errors"]))
            key = result["doc_id"], section
            if key not in ground_truths:
                ground_truths[key] = load_gt(ground_truth_dir, *key)
            ground_truth = ground_truths[key]
            row["results_without_ground_truth"] = int(ground_truth is None)
            schema = schemas[section]
            if result.get("structured_output") and isinstance(result.get("response_format"), dict):
                schema = result["response_format"].get("json_schema", {}).get("schema", schema)
            row.update(_field_statistics(result, ground_truth, schema, match_threshold, evaluation_policy))
            if not api_failure and result.get("raw_json_valid") is not None:
                row.update(raw_checked_results=1, raw_json_valid_results=int(result["raw_json_valid"]),
                           raw_schema_valid_results=int(bool(result.get("raw_schema_valid"))))
        for target in (totals, sections[section]):
            for name, value in row.items():
                target[name] += value

    for section, counts in [(None, totals), *sections.items()]:
        counts.update(diagnostic_metrics(counts))
        for name in ("raw_json_valid", "raw_schema_valid"):
            counts[name + "_rate"] = (counts[name + "_results"] / counts["raw_checked_results"]
                                     if counts["raw_checked_results"] else None)
        counts["documents"] = len(documents if section is None else section_documents[section])
        counts["api_failure_documents"] = sorted(api_documents if section is None else section_api_documents[section])
        counts["api_failure_rate"] = counts["api_failures"] / counts["results"] if counts["results"] else None
        non_api_results = counts["results"] - counts["api_failures"] - counts["unreadable_results"]
        counts["schema_failure_rate"] = ((counts["schema_failures"] / non_api_results)
                                         if non_api_results else None)
    totals["sections"] = sum(counts["results"] > 0 for counts in sections.values())
    schema_fields = {section: wf.count_extraction_fields(schema, None)["schema_field_count"]
                     if schema is not None else None for section, schema in schemas.items()}
    report = dict(
        model=metadata["model"], config=sanitize_config(metadata.get("config", {})),
        **{key: value for key, value in metadata.items() if key not in ("model", "config")},
        started_at=started_at.isoformat(),
        finished_at=dt.datetime.now(dt.timezone.utc).isoformat(),
        status="completed" if completed else "interrupted",
        workload=dict(documents=metadata["documents"], sections=len(sections),
                      schema_fields=sum(value or 0 for value in schema_fields.values()),
                      schema_fields_by_section=schema_fields, planned_results=metadata["planned_results"]),
        run_statistics=stats.as_dict(), result_statistics=totals, section_statistics=sections,
        field_evaluation=dict(evaluation_policy=evaluation_policy, scope="total", match_threshold=match_threshold,
                              ground_truth_dir=str(ground_truth_dir), api_failures_excluded=True),
        api_failure_documents=sorted(api_documents), api_failures=api_failures,
        schema_failures=schema_failures, unreadable_results=unreadable_results,
        example_provenance=example_provenance,
    )
    directory = Path(destination) / "runs"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{started_at.strftime('%Y%m%dT%H%M%S.%fZ')}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
