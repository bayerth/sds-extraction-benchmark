"""Prepare, run and score the matched thematic E4B Zero-shot reasoning study."""

import argparse
import csv
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from dotenv import load_dotenv
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "thematic_matrix_r4_20261213"))
import matrix as m

previous, runtime, runner, workflow = m.previous, m.runtime, m.runner, m.workflow
OUT = ROOT / "real_runs/thematic-e4b-reasoning-20261215"
MANIFEST = HERE / "manifest.json"
CONTROLS = HERE / "controls.json"
MODEL = m.LOCAL["E4B"]
MODES = {"Text": "text", "Images": "images"}


def load(mode):
    path = HERE / f"none-{MODES[mode]}.yaml"
    cfg = dict(runner.load_config(path), config_file=m.relative(path))
    m.check_local(cfg)
    assert cfg["models"][0]["model"] == MODEL and cfg["reasoning"] == "none"
    assert cfg["modes"] == [m.MODES[mode]] and cfg["strategies"] == ["zero-shot"]
    assert set(cfg["sections"]) == set(previous.THEMES) and len(previous.keys(cfg)) == 110
    return cfg


def verify_manifest():
    assert runtime.sha(MANIFEST) == MANIFEST.with_suffix(".sha256").read_text().strip()
    manifest = json.loads(MANIFEST.read_bytes())
    for path, digest in manifest["files"].items():
        if runtime.sha(ROOT / path) != digest:
            raise ValueError(f"Frozen file changed: {path}")
    assert runner.environment()["packages"] == manifest["packages"]
    return manifest


def controls():
    return {(r["mode"], r["doc"], r["theme"]): r for r in json.loads(CONTROLS.read_bytes())}


def verify_requests(specs):
    seen = set()
    with patch.object(workflow, "build_prompt", m.prompt):
        for mode in MODES:
            cfg = load(mode)
            extractor = m.extractor(cfg)
            for pdf in runner.documents(cfg):
                for theme in cfg["sections"]:
                    key = (mode, pdf.stem, theme)
                    spec = specs[key]
                    req = extractor.prepare_section_request(pdf, theme)
                    row = json.loads((ROOT / spec["source"]).read_bytes())
                    previous.verify_response(row, cfg, req)
                    assert row["prompt_sha1"] == spec["prompt"] and row["reasoning_tokens"] > 0
                    assert row["parse_status"] != "failed" and not req["examples"] and not req["task"]
                    assert runtime.sha(ROOT / spec["source"]) == spec["sha"]
                    assert runtime.sha(pdf) == spec["pdf_sha256"]
                    assert hashlib.sha256(req["user_message"].encode()).hexdigest() == spec["user_sha256"]
                    gt = runner.load_gt(cfg["ground_truth_dir"], pdf.stem, theme)
                    assert gt is not None and not workflow.validate(gt, req["schema"])
                    seen.add(key)
    assert seen == specs.keys() and len(seen) == 220


def prepare():
    if MANIFEST.exists():
        raise FileExistsError("This reasoning run is already frozen")
    previous_manifest = json.loads(m.MANIFEST.read_bytes())
    assert runtime.sha(m.MANIFEST) == m.MANIFEST.with_suffix(".sha256").read_text().strip()
    assert runtime.verify()
    template = yaml.safe_load((m.HERE / "e4b-text-cot.yaml").read_bytes())
    archive_path = m.BASE / "cases.csv"
    assert runtime.sha(archive_path) == previous_manifest["files"][m.relative(archive_path)]
    with archive_path.open() as stream:
        old = {(r["mode"], r["doc"], r["theme"]): r for r in csv.DictReader(stream)
               if r["panel"] == "A" and r["model"] == "E4B" and r["strategy"] == "ZS"}
    expected = {p: d for p, d in previous_manifest["files"].items()
                if p.startswith(("prompts/thematic/", "ground_truth_thematic_r2-r5/"))}
    for name in ("runtime.py", "scorer.py"):
        path = m.relative(Path(m.final.__file__).with_name(name))
        expected[path] = previous_manifest["files"][path]
    for path, digest in expected.items():
        assert runtime.sha(ROOT / path) == digest, path
    files = {ROOT / p for p in expected} | {archive_path, m.MANIFEST, Path(__file__), HERE / "analyze.py"}
    files.update(Path(module.__file__) for module in (m, previous, runtime, m.final, runner, workflow))
    files.update((ROOT / "schemas_thematic_r2-r2").glob("*.json"))
    files.update(ROOT / p for p in runtime.verify()["files"])
    files.update(ROOT / p for p in ("src/connectors/pdf_connector.py", "src/connectors/model_runtime.py",
                                     "src/experiment_protocol.py", "src/run_gemma_paper_once.py"))
    entries = []
    configs = []
    for mode, name in MODES.items():
        path = HERE / f"none-{name}.yaml"
        cfg = dict(template, modes=[m.MODES[mode]], strategies=["zero-shot"], sections=list(previous.THEMES),
                   reasoning="none", extraction_dir=m.relative(OUT / name / "raw"),
                   output_dir=m.relative(OUT / name / "evaluations"), text_cache_dir=m.relative(OUT / "text-cache"),
                   protocol_config=m.relative(path), protocol_manifest=m.relative(MANIFEST),
                   scientific_note="Thematic E4B Zero-shot, None versus the archived R4 Low controls.")
        path.write_text(yaml.safe_dump(cfg, sort_keys=False))
        cfg = load(mode)
        configs.append(m.relative(path))
        files.add(path)
        with patch.object(workflow, "build_prompt", m.prompt):
            extractor = m.extractor(cfg)
            for pdf in runner.documents(cfg):
                assert runtime.sha(pdf) == previous_manifest["files"][m.relative(pdf)]
                files.add(pdf)
                for theme in cfg["sections"]:
                    record = old.pop((mode, pdf.stem, theme))
                    req = extractor.prepare_section_request(pdf, theme)
                    assert m.dynamic.prompt_hash(req["system_message"]) == record["prompt"]
                    entries.append(dict(record, pdf_sha256=runtime.sha(pdf),
                                        user_sha256=hashlib.sha256(req["user_message"].encode()).hexdigest()))
                    files.add(ROOT / record["source"])
    assert not old and len(entries) == 220
    CONTROLS.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
    files.add(CONTROLS)
    verify_requests(controls())
    manifest = dict(configs=configs, packages=runner.environment()["packages"],
                    files={m.relative(p): runtime.sha(p) for p in sorted(files)})
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    MANIFEST.with_suffix(".sha256").write_text(runtime.sha(MANIFEST) + "\n")


def saved(mode):
    cfg = load(mode)
    rows = previous.paths(cfg)
    assert rows.keys() <= previous.keys(cfg)
    return rows


def verify_none(row):
    if (row.get("reasoning_tokens") or 0) > 0:
        raise ValueError("LM Studio reported reasoning tokens with reasoning_effort=none. Inspect the saved response.")
    info = row.get("model_runtime") or {}
    if not runner.is_api_failure(row) and info.get("context_length_loaded") != 131072:
        raise ValueError("Gemma E4B needs the archived 131072-token context for this comparison.")


def run():
    verify_manifest()
    load_dotenv(ROOT / ".env", override=False)
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = "localhost,127.0.0.1,::1"
    OUT.mkdir(parents=True, exist_ok=True)
    save_result = workflow.save_result

    def checked_save(row, directory):
        path = save_result(row, directory)
        verify_none(vars(row))
        return path

    with (OUT / ".local.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with m.dynamic.parent.protocol.serving("e4b"), patch.object(workflow, "save_result", checked_save), \
                patch.object(previous, "OUT", OUT):
            m.final.install_evaluation()
            for mode in MODES:
                cfg = load(mode)
                rows = [json.loads(p.read_bytes()) for p in saved(mode).values()]
                for row in rows:
                    verify_none(row)
                if len(rows) == 110 and not any(runner.is_api_failure(row) for row in rows):
                    continue
                print(f"Starting {mode} Zero-shot, reasoning none", flush=True)
                previous.run_arm("e4b-images", cfg)
        with patch("socket.socket.connect", side_effect=RuntimeError("Offline scoring only")):
            from paper_experiments.thematic_e4b_reasoning_20261215.analyze import complete
            complete()


def status():
    for mode in MODES:
        rows = [json.loads(p.read_bytes()) for p in saved(mode).values()]
        print(json.dumps(dict(mode=mode, planned=110, stored=len(rows),
                              api_failed=sum(runner.is_api_failure(row) for row in rows),
                              positive_reasoning=sum((row.get("reasoning_tokens") or 0) > 0 for row in rows))))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "check", "status", "run", "evaluate"))
    action = parser.parse_args(argv).action
    os.chdir(ROOT)
    if action == "run":
        run()
        return
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline only")):
        if action == "prepare":
            prepare()
        elif action == "check":
            verify_manifest()
            verify_requests(controls())
            print("Verified 220 Zero-shot requests and their 220 archived Low controls offline.")
        elif action == "status":
            status()
        else:
            from paper_experiments.thematic_e4b_reasoning_20261215.analyze import complete
            if not OUT.is_dir():
                raise ValueError("The None run has no stored responses yet")
            with (OUT / ".local.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                complete()


if __name__ == "__main__":
    main()
