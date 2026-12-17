"""Run and score both Zero-shot reasoning arms on one E4B MLX deployment."""

import argparse
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import httpx
import yaml
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from paper_experiments.thematic_e4b_reasoning_20261215 import run as gguf
from paper_experiments.thematic_e4b_reasoning_20261215 import analyze as paired
from src.run_extract_batch import connection_options

m, previous, runner, workflow = gguf.m, gguf.previous, gguf.runner, gguf.workflow
sol = paired.sol
OUT = ROOT / "real_runs/thematic-e4b-mlx-reasoning-20261215"
MANIFEST, REPORT = HERE / "manifest.json", HERE / "results"
MODEL, VARIANT = "google/gemma-4-e4b", "google/gemma-4-e4b@4bit"
CONDITIONS = tuple((mode, effort) for mode in gguf.MODES for effort in ("none", "low"))


def load(mode, effort):
    path = HERE / f"{gguf.MODES[mode]}-{effort}.yaml"
    cfg = dict(runner.load_config(path), config_file=m.relative(path))
    model, = cfg["models"]
    assert model["provider"] == "lmstudio" and model["model"] == MODEL
    assert cfg["connection"] == m.LOCAL_CONNECTION and cfg["reasoning"] == effort
    assert cfg["modes"] == [m.MODES[mode]] and cfg["strategies"] == ["zero-shot"]
    assert len(previous.keys(cfg)) == 110 and cfg["repetitions"] == 1
    return cfg


def verify_manifest():
    sha = m.runtime.sha
    assert sha(MANIFEST) == MANIFEST.with_suffix(".sha256").read_text().strip()
    manifest = json.loads(MANIFEST.read_bytes())
    for path, digest in manifest["files"].items():
        if sha(ROOT / path) != digest:
            raise ValueError(f"Frozen file changed: {path}")
    assert runner.environment()["packages"] == manifest["packages"]


def prepare():
    if MANIFEST.exists():
        raise FileExistsError("The MLX reasoning plan is already frozen")
    inherited = gguf.verify_manifest()
    gguf.verify_requests(gguf.controls())
    files = {path: sha for path, sha in inherited["files"].items() if not path.startswith("real_runs/")}
    files[m.relative(Path(__file__))] = m.runtime.sha(__file__)
    for module in (paired.sol, paired.carbon, paired.gemma):
        files[m.relative(Path(module.__file__))] = m.runtime.sha(module.__file__)
    configs = []
    for mode, effort in CONDITIONS:
        name = f"{gguf.MODES[mode]}-{effort}"
        path = HERE / (name + ".yaml")
        cfg = yaml.safe_load((gguf.HERE / f"none-{gguf.MODES[mode]}.yaml").read_bytes())
        cfg["models"][0]["model"] = MODEL
        cfg.update(reasoning=effort, text_cache_dir=m.relative(OUT / "text-cache"),
                   extraction_dir=m.relative(OUT / name / "raw"), output_dir=m.relative(OUT / name / "evaluations"),
                   protocol_config=m.relative(path), protocol_manifest=m.relative(MANIFEST),
                   scientific_note="Paired E4B MLX 4-bit Zero-shot reasoning ablation with fresh None and Low arms")
        path.write_text(yaml.safe_dump(cfg, sort_keys=False))
        load(mode, effort)
        configs.append(m.relative(path))
        files[m.relative(path)] = m.runtime.sha(path)
    MANIFEST.write_text(json.dumps(dict(configs=configs, packages=inherited["packages"], files=files), indent=2) + "\n")
    MANIFEST.with_suffix(".sha256").write_text(m.runtime.sha(MANIFEST) + "\n")


def verify_loaded(cfg):
    options = connection_options("lmstudio", **cfg["connection"])
    response = httpx.get("http://localhost:1234/api/v1/models", timeout=10, trust_env=False,
                         headers={"Authorization": "Bearer " + options["api_key"]})
    response.raise_for_status()
    matches = [row for row in response.json()["models"] if row["key"] == MODEL]
    if len(matches) != 1:
        raise ValueError(f"Load {VARIANT} with instance ID {MODEL} in LM Studio.")
    item, = matches
    instances = item.get("loaded_instances", [])
    capability = item.get("capabilities", {})
    if (item.get("selected_variant") != VARIANT or item.get("format") != "mlx" or len(instances) != 1
            or not capability.get("vision") or not {"off", "on"} <= set(capability.get("reasoning", {}).get("allowed_options", []))):
        raise ValueError(f"Load the vision-enabled {VARIANT} with the Off/On reasoning control.")
    instance, = instances
    if instance.get("id") != MODEL or instance.get("config", {}).get("context_length") != 131072:
        raise ValueError(f"Load instance {MODEL} with a 131072-token context.")
    print(f"Verified {MODEL} / {VARIANT}, 131072 tokens, Off/On reasoning available.", flush=True)


def check_row(raw, effort):
    if runner.is_api_failure(raw):
        return
    info = raw["model_runtime"]
    if info.get("selected_variant") != VARIANT or info.get("context_length_loaded") != 131072:
        raise ValueError("An unexpected MLX variant or context was used. Inspect the saved response.")
    if effort == "none":
        gguf.verify_none(raw)


def collect():
    rows = []
    specs = gguf.controls()
    for mode, effort in CONDITIONS:
        cfg = load(mode, effort)
        sources = previous.paths(cfg)
        if sources.keys() != previous.keys(cfg):
            raise ValueError(f"{mode} {effort}: {len(sources)}/110 responses are stored")
        for (doc, theme), path in sources.items():
            raw = json.loads(path.read_bytes())
            check_row(raw, effort)
            control = specs[mode, doc, theme]
            assert raw["prompt_sha1"] == control["prompt"] and not raw["example_sources"]
            assert raw["prompt_layout"] == "system-v1" and not raw["structured_output"]
            with patch.object(sol.batch, "MODEL", MODEL):
                row = sol.score(dict(mode=mode, strategy="ZS", doc=doc, theme=theme,
                                     source=m.relative(path), sha=m.runtime.sha(path)))
            info = raw["model_runtime"]
            observations = info.get("overnight_request") or {}
            rows.append(dict(row, effort=effort, seconds=raw["latency_s"], timestamp=raw["timestamp"],
                             load_config=info["load_config"], section_start=observations.get("section_31b_at_start"),
                             section_end=observations.get("section_31b_at_end")))
    low = {(r["mode"], r["doc"], r["theme"]): r for r in rows if r["effort"] == "low"}
    assert len(low) == 220 and len(rows) == 440
    for row in rows:
        control = low[row["mode"], row["doc"], row["theme"]]
        assert row["tp"]+row["fn"] == control["tp"]+control["fn"]
        row["load_matches_low"] = row["load_config"] == control["load_config"]
    assert all(any(r["effort"] == "low" and r["mode"] == mode and r["reasoning_tokens"] > 0 for r in rows)
               for mode in gguf.MODES)
    return rows


def evaluate():
    with patch("socket.socket.connect", side_effect=RuntimeError("Evaluation is offline")):
        rows = collect()
        results = paired.tables(rows)
        text = paired.render(results).replace(
            "All 220 new requests used reasoning `none` on Gemma 4 E4B GGUF Q4_K_M and were paired with the 220 archived R4 Zero-shot `low` responses.",
            "The two fresh Zero-shot arms use the same Gemma 4 E4B MLX 4-bit variant. Both modes use 110 `none` and 110 `low` responses.").replace(
            "the archived controls", "the fresh MLX Low controls").replace("All new responses recorded zero reasoning tokens.",
            "All None responses recorded zero reasoning tokens.")
        REPORT.mkdir(exist_ok=True)
        files = {r["source"]: r["sha"] for r in rows}
        with patch.object(sol, "REPORT", REPORT):
            for name, data in results.items():
                sol.save(name + ".csv", data)
            (REPORT / "README.md").write_text(text)
            for path in (MANIFEST, Path(__file__), REPORT / "README.md", *REPORT.glob("*.csv")):
                files[m.relative(path)] = m.runtime.sha(path)
            sol.batch.write_json(REPORT / "sources.json", files)
            sol.archive(files)
        last = max(datetime.fromisoformat(r["timestamp"]) for r in rows)
        heading = f"## {last.astimezone().date()} — E4B MLX thematic Zero-shot None/Low completed"
        for name, body in (("PAPER_JOURNAL.md", text.split("\n\n", 1)[1]),
                           ("PROJECT_JOURNAL.md", "Evaluated all 220 matched E4B MLX Zero-shot pairs with scorer v7.")):
            path = ROOT / name
            if heading not in path.read_text():
                with path.open("a") as out:
                    out.write(f"\n{heading}\n\n{body.rstrip()}\n\n[Report and evidence]({m.relative(REPORT)}/README.md).\n")
        print(REPORT / "README.md")


def run():
    load_dotenv(ROOT / ".env", override=False)
    os.environ["NO_PROXY"] = os.environ["no_proxy"] = "localhost,127.0.0.1,::1"
    save_result = workflow.save_result
    with m.dynamic.parent.protocol.serving("e4b"), patch.object(m.dynamic.parent, "verify_selection", verify_loaded), \
            patch.object(previous, "OUT", OUT):
        m.final.install_evaluation()
        for mode, effort in CONDITIONS:
            cfg = load(mode, effort)
            paths = previous.paths(cfg)
            rows = [json.loads(p.read_bytes()) for p in paths.values()]
            for row in rows:
                check_row(row, effort)
            if len(rows) == 110 and not any(runner.is_api_failure(row) for row in rows):
                continue

            def guard(row, directory):
                path = save_result(row, directory)
                check_row(vars(row), effort)
                return path

            print(f"Starting {mode} Zero-shot, reasoning {effort}, MLX 4-bit", flush=True)
            with patch.object(workflow, "save_result", guard):
                previous.run_arm("e4b-images", cfg)
    evaluate()


def status():
    for mode, effort in CONDITIONS:
        rows = [json.loads(p.read_bytes()) for p in previous.paths(load(mode, effort)).values()]
        failures = sum(runner.is_api_failure(row) for row in rows)
        print(f"{mode} {effort}: {len(rows) - failures}/110 complete, {failures} API failures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "check", "status", "run", "evaluate"))
    action = parser.parse_args().action
    os.chdir(ROOT)
    if action == "prepare":
        with patch("socket.socket.connect", side_effect=RuntimeError("Preparation is offline")):
            prepare()
        return
    verify_manifest()
    if action in ("check", "status"):
        status()
        return
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / ".local.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        (run if action == "run" else evaluate)()


if __name__ == "__main__":
    main()
