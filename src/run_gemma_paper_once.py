"""Prepare, run or evaluate the single-repetition Gemma section-paper experiments."""
import argparse
import fcntl
import json
import os
import re
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest.mock import patch

import httpx

from src import run_experiments_paper as paper
from src import run_gemma_e4b_paper as e4b
from src.run_logging import is_api_failure
from src.connectors.model_runtime import lmstudio_origin
from src.run_extract_batch import connection_options


def single_config(source):
    root = Path(source["output_dir"]).parent
    target = root.with_name(root.name + "-1x")
    paths = {key: str(target / Path(source[key]).relative_to(root))
             for key in ("extraction_dir", "output_dir", "text_cache_dir")}
    return {**source, **paths, "repetitions": 1}


def loaded_31b_config(cfg):
    model, = cfg["models"]
    if model["model"] != "google/gemma-4-31b@q4_k_m":
        raise ValueError("Unexpected released 31B model selector")
    root = Path(cfg["output_dir"]).parent
    target = root.with_name(root.name + "-gguf")
    paths = {key: str(target / Path(cfg[key]).relative_to(root))
             for key in ("extraction_dir", "output_dir", "text_cache_dir")}
    return {**cfg, **paths, "models": [{**model, "model": "gemma-4-31b-gguf"}]}


def verify_loaded_31b(cfg):
    model, = cfg["models"]
    options = connection_options(model["provider"], **cfg["connection"])
    origin = lmstudio_origin(options["base_url"])
    response = httpx.get(origin + "/api/v1/models", timeout=10,
                         headers={"Authorization": "Bearer " + options["api_key"]})
    response.raise_for_status()
    matches = [(m, i) for m in response.json()["models"] for i in m.get("loaded_instances", [])
               if i["id"] == model["model"]]
    if not matches:
        raise ConnectionError("Waiting for loaded gemma-4-31b-gguf instance")
    if len(matches) != 1:
        raise ValueError("Expected exactly one loaded gemma-4-31b-gguf instance")
    item, instance = matches[0]
    if (item["key"] != "gemma-4-31b" or item["format"] != "gguf"
            or item["quantization"]["name"] != "Q4_K_M" or not item["capabilities"]["vision"]
            or instance["engine"] != "llama.cpp" or len(item["loaded_instances"]) != 1
            or instance["config"]["context_length"] < cfg["context_length"]):
        raise ValueError("Expected vision-capable Gemma 31B GGUF Q4_K_M with the paper context")
    print("Verified gemma-4-31b-gguf, GGUF Q4_K_M", flush=True)


def first_results(cfg):
    """Build the native resume filenames for the frozen section-paper design."""
    wf = paper.workflow
    docs = paper.runner.documents(cfg)
    for model, mode, strategy in paper.runner.configurations(cfg):
        model_dir = re.sub(r"[^A-Za-z0-9.\-]+", "--", model["model"])
        examples = wf.strategy_example_files(strategy, cfg["prompt_dir"], cfg.get("example_files"))
        for pdf in docs:
            for section in cfg["sections"]:
                result = wf.ExtractionResult(pdf.stem, section, mode, strategy,
                                             model["provider"], model["model"], 0)
                result.protocol = paper.runner.resolve_protocol(model["provider"], model["protocol"])
                result.prompt_layout = cfg["prompt_layout"]
                result.prompt_variant = wf.prompt_variant(cfg["prompt_dir"])
                result.example_files = examples
                yield Path(model_dir) / strategy / result.filename(), result


def import_first(source, target, expected):
    if target.exists() or not source.is_file():
        return False
    if not paper.workflow.should_skip_result(source, retry_api_failures_only=True):
        return False
    payload = source.read_bytes()
    record = json.loads(payload)
    for key in ("doc_id", "section", "mode", "strategy", "model", "provider", "repetition"):
        if record[key] != getattr(expected, key):
            raise ValueError(f"Result identity mismatch for {key} in {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    # Publish an independent byte-for-byte copy without replacing an existing result.
    with NamedTemporaryFile(dir=target.parent, suffix=".partial") as tmp:
        tmp.write(payload)
        tmp.flush()
        try:
            os.link(tmp.name, target)
        except FileExistsError:
            return False
    return True


def prepare(sources, targets):
    planned = completed = imported = 0
    for source, target in zip(sources, targets, strict=True):
        digest = source["paper_manifest_sha256"]
        paper.r4._bind_extraction({**source, "dry_run": True}, digest)
        paper.r4._bind_extraction(target, digest)
        with paper.policy_runtime(target):
            for path, expected in first_results(target):
                origin = Path(source["extraction_dir"]) / path
                destination = Path(target["extraction_dir"]) / path
                imported += import_first(origin, destination, expected)
                completed += paper.workflow.should_skip_result(destination, retry_api_failures_only=True)
                planned += 1
    if planned != 960:
        raise ValueError(f"Expected 960 cases, found {planned}")
    print(f"Planned: {planned}; newly imported: {imported}; completed: {completed}; "
          f"remaining: {planned - completed}", flush=True)


def show_status(targets):
    planned = completed = api_errors = archived = 0
    for cfg in targets:
        root = Path(cfg["extraction_dir"])
        archived += sum(1 for _ in root.glob("*/*/.api_attempts/*.attempt"))
        with paper.policy_runtime(cfg):
            for path, _ in first_results(cfg):
                planned += 1
                result = root / path
                if result.is_file():
                    if is_api_failure(json.loads(result.read_bytes())):
                        api_errors += 1
                    else:
                        completed += 1
    print(f"{completed}/{planned} completed ({completed / planned:.1%}), "
          f"{planned - completed} remaining | API errors: {api_errors} current, "
          f"{archived} archived")


def transient_api_error(error):
    error = error or {}
    detail = (str(error.get("message", "")) + " " + str(error.get("response_body", ""))).lower()
    return ("lm link connection" in detail or "peer_keepalive_timeout" in detail
            or error.get("http_status") in (408, 429, 500, 502, 503, 504)
            or error.get("exception_type") in {"APIConnectionError", "APITimeoutError",
                                               "ConnectError", "ReadTimeout", "RemoteProtocolError"})


def run_with_recovery(targets, model):
    delay = 15
    save = paper.workflow.save_result
    while True:
        saved_error = None

        def record_result(result, destination):
            nonlocal saved_error, delay
            path = save(result, destination)
            if is_api_failure(vars(result)):
                saved_error = result.api_error
            else:
                delay = 15
            return path

        try:
            if model == "e4b":
                e4b.verify_selection(targets[0])
            elif model == "31b-gguf":
                verify_loaded_31b(targets[0])
            with patch.object(paper.workflow, "save_result", record_result):
                return paper.execute("run", targets)
        except (ConnectionError, httpx.TransportError) as error:
            reason = str(error)
        except httpx.HTTPStatusError as error:
            if not transient_api_error({"http_status": error.response.status_code,
                                        "response_body": error.response.text}):
                raise
            reason = f"HTTP {error.response.status_code}"
        except RuntimeError as error:
            if not str(error).startswith("API failure saved;") or not transient_api_error(saved_error):
                raise
            reason = str(saved_error)
        print(f"LM Studio temporarily unavailable: {reason}. Resuming in {delay}s.", flush=True)
        time.sleep(delay)
        delay = min(delay * 2, 300)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run", "evaluate", "status"))
    parser.add_argument("model", choices=("e4b", "31b", "31b-gguf"))
    args = parser.parse_args()
    sources = (e4b.load_parts() if args.model == "e4b" else
               paper.load_plan(paper.PLAN_DIR / "gemma-4-31b-real-none.yaml"))
    if args.model == "31b-gguf":
        sources = [loaded_31b_config(cfg) for cfg in sources]
    targets = [single_config(cfg) for cfg in sources]
    if args.action == "status":
        show_status(targets)
        return
    if args.action == "prepare":
        prepare(sources, targets)
        return
    paper.runner.logger = paper.runner.get_console_logger(__name__, level="INFO")
    if args.action == "run":
        paper.runner.load_dotenv(paper.ROOT / ".env", override=False)
        root = Path(targets[0]["output_dir"]).parent
        root.mkdir(parents=True, exist_ok=True)
        with (root / ".section-run.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SystemExit(f"A section launcher is already running under {root}") from None
            prepare(sources, targets)
            print(run_with_recovery(targets, args.model))
        return
    print(paper.execute(args.action, targets))


if __name__ == "__main__":
    main()
