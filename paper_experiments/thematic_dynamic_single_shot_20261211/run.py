"""Frozen eleven-theme Abamectin pilot with one matched example per theme."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from paper_experiments.thematic_fixed_single_shot_abamectin_20261211 import run as parent
from src.experiment_protocol import run_protocol

runtime = parent.runtime
workflow = parent.workflow
runner = parent.runner
THEME_REUSED = "World_Handling_and_Storage"
EXAMPLE_SLOT = "theme-matched-sds-excerpt.pdf"


def load(arm):
    path = HERE / f"{arm}.yaml"
    cfg = runner.load_config(path)
    cfg["config_file"] = str(path.relative_to(ROOT))
    return cfg


def example(theme):
    return json.loads((HERE / "examples" / f"{theme}.json").read_text())


def reused_control():
    path = HERE / "reused_control.json"
    entry = json.loads(path.read_text())
    source = ROOT / entry["path"]
    if runtime.sha(source) != entry["sha256"]:
        raise ValueError("The archived Handling and Storage baseline changed")
    return json.loads(source.read_text())


class DynamicExtractor(workflow.SDSExtractor):
    def _few_shot_examples(self, section, target_pdf, logger):
        demo = example(section)
        if demo["document"] == Path(target_pdf).name:
            raise ValueError("Example document overlaps target")
        self.example_sources = [
            {key: value for key, value in demo.items() if key not in {"source", "output"}}
        ]
        return [(EXAMPLE_SLOT, demo["source"], json.dumps(demo["output"], ensure_ascii=False))]


def build_prompt(schema, strategy="zero-shot", examples=None, prompt_dir=None,
                 prompt_layout="system-v1", structured_output=False):
    if strategy == "zero-shot":
        return runtime.build_prompt(schema, strategy, examples, prompt_dir,
                                    prompt_layout, structured_output)
    if strategy != "few-shot" or len(examples or []) != 1:
        raise ValueError("Select Zero-shot or exactly one same-theme demonstration")
    _, source, answer = examples[0]
    theme = runtime.scorer.theme_of({}, schema)
    demo = example(theme)
    if source != demo["source"] or json.loads(answer) != demo["output"]:
        raise ValueError("Wrong thematic demonstration")
    baseline = runtime.build_prompt(schema, "zero-shot", None, prompt_dir,
                                    prompt_layout, structured_output)
    return (
        baseline + "\n\n# Demonstration\n"
        "The source excerpt and reference answer below belong to the named EXAMPLE SDS. "
        "The example uses the same theme and JSON schema shown above. Extract only the "
        "TARGET SDS and preserve its own facts, wording, and associations.\n\n"
        f"EXAMPLE DOCUMENT: {demo['document']}\nEXAMPLE THEME: {theme}\n"
        "BEGIN EXAMPLE SOURCE\n" + source + "\nEND EXAMPLE SOURCE\n\n"
        "BEGIN EXAMPLE ANSWER\n"
        + json.dumps(demo["output"], ensure_ascii=False, indent=2)
        + "\nEND EXAMPLE ANSWER\n\nReturn only the JSON for the TARGET SDS."
    )


def prepared_request(cfg, pdf, theme, strategy, cache=None):
    extractor = DynamicExtractor(None, "lmstudio", "pymupdf", strategy,
        schema_dir=cfg["schema_dir"], prompt_dir=cfg["prompt_dir"],
        example_files=cfg.get("example_files") if strategy == "few-shot" else None,
        ascii_normalize=False, write_text_cache=False,
        text_cache_dir=cache or cfg["text_cache_dir"])
    return extractor.prepare_section_request(pdf, theme)


def prompt_hash(prompt):
    return hashlib.sha1(prompt.encode()).hexdigest()[:12]


def check_pair():
    zero, single = (load(arm) for arm in ("zero-shot", "single-shot"))
    differences = {k for k in zero.keys() | single.keys() if zero.get(k) != single.get(k)}
    assert differences == {"strategies", "sections", "example_files", "extraction_dir",
                           "output_dir", "text_cache_dir", "protocol_config", "config_file",
                           "scientific_note"}
    assert set(single["sections"]) - set(zero["sections"]) == {THEME_REUSED}
    stored = reused_control()
    assert stored["mode"] == "pymupdf" and stored["strategy"] == "zero-shot"
    assert stored["model"] == single["models"][0]["model"]
    assert stored["model_runtime"]["context_length_loaded"] == single["context_length"]
    assert not runner.is_api_failure(stored) and stored["parse_status"] != "failed"
    pdf, = runner.documents(single)
    with TemporaryDirectory() as scratch:
        for section in single["sections"]:
            baseline = prepared_request(zero, pdf, section, "zero-shot", scratch)
            with_demo = prepared_request(single, pdf, section, "few-shot", scratch)
            prompt = baseline.pop("system_message")
            assert with_demo.pop("system_message").startswith(prompt + "\n\n# Demonstration\n")
            assert not baseline.pop("examples") and not baseline.pop("example_sources")
            assert len(with_demo.pop("examples")) == len(with_demo.pop("example_sources")) == 1
            assert baseline == with_demo
            schema = baseline["schema"]
            gt = runner.load_gt(single["ground_truth_dir"], pdf.stem, section)
            assert gt is not None and not workflow.validate(gt, schema)
            assert not workflow.validate(example(section)["output"], schema)
            native = runtime.scorer.evaluate_fields(gt, gt, schema)
            facts = runtime.scorer.evaluate_fact_based(gt, gt)
            assert all(native.counts[k] == 0 for k in ("FP", "FN", "WV", "PC"))
            assert facts["fact_based_fp"] == facts["fact_based_fn"] == 0
            if section == THEME_REUSED:
                assert stored["prompt_sha1"] == prompt_hash(prompt)
                assert stored["input_chars"] == baseline["input_chars"]
    print("Verified 11 paired prompts, demonstration schemas and target references.")
    print("Handling and Storage Zero-shot matches the archived prompt and input length.")
    print("Planned new calls: Zero-shot 10, dynamic Single-shot 11. No endpoint calls.")


def records(cfg):
    raw = Path(cfg["extraction_dir"])
    results = {}
    for path in raw.rglob("*.json"):
        row = json.loads(path.read_bytes())
        if not {"doc_id", "section", "strategy", "parse_status"} <= row.keys():
            continue
        theme = row["section"]
        if (row["doc_id"] != cfg["documents"][0] or row["model"] != cfg["models"][0]["model"]
                or row["mode"] != "pymupdf" or row["strategy"] != cfg["strategies"][0]
                or row["repetition"] != 0 or theme not in cfg["sections"] or theme in results):
            raise ValueError(f"Unexpected or duplicate response: {path}")
        results[theme] = row
    return results


def compare():
    zero, single = (load(arm) for arm in ("zero-shot", "single-shot"))
    controls, treatments = records(zero), records(single)
    controls[THEME_REUSED] = reused_control()
    expected = set(single["sections"])
    if set(controls) != expected or set(treatments) != expected:
        raise ValueError(f"Missing pairs. Zero-shot: {sorted(expected - controls.keys())}; "
                         f"Single-shot: {sorted(expected - treatments.keys())}")
    result = {}
    for theme in single["sections"]:
        schema = workflow.load_schema(theme, single["schema_dir"])
        gt = runner.load_gt(single["ground_truth_dir"], single["documents"][0], theme)
        result[theme] = {}
        for label, rows in (("zero_shot", controls), ("single_shot", treatments)):
            response = rows[theme]
            if runner.is_api_failure(response):
                raise ValueError(f"Unresolved API failure: {theme}/{label}")
            prediction = response["data"]
            contents = runtime.scorer.evaluate_fields(prediction, gt, schema)
            facts = runtime.scorer.evaluate_fact_based(prediction, gt)
            tp, fp, fn, wv, pc = (contents.counts[k] for k in ("TP", "FP", "FN", "WV", "PC"))
            denom = 2 * tp + fp + fn + 2 * wv + pc
            result[theme][label] = dict(
                content_f1=2 * tp / denom if denom else None,
                content_counts=dict(contents.counts), facts=facts,
                schema_errors=response["schema_errors"], parse_status=response["parse_status"],
                prompt_sha1=response["prompt_sha1"])
        a, b = result[theme].values()
        print(theme, "content F1", a["content_f1"], "->", b["content_f1"],
              "fact F1", a["facts"]["fact_based_f1"], "->", b["facts"]["fact_based_f1"])
    path = Path(single["output_dir"]).parent / "paired_comparison.json"
    path.write_text(json.dumps(runtime.strict_json(result), ensure_ascii=False, indent=2) + "\n")
    print(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "status", "run", "compare"))
    parser.add_argument("--arm", choices=("zero-shot", "single-shot"))
    args = parser.parse_args(argv)
    if args.action == "run" and not args.arm:
        parser.error("run requires --arm")
    os.chdir(ROOT)
    runtime.verify()
    with parent.protocol.serving("e4b"), patch.object(workflow, "build_prompt", build_prompt), patch.object(
        workflow, "SDSExtractor", DynamicExtractor
    ):
        if args.action == "run":
            from dotenv import load_dotenv
            load_dotenv(ROOT / ".env", override=False)
            cfg = load(args.arm)
            with run_protocol(cfg):
                parent.verify_selection(cfg)
            runner.run(cfg)
        else:
            for arm in ("zero-shot", "single-shot"):
                cfg = load(arm)
                with run_protocol(cfg):
                    if args.action == "status":
                        rows = records(cfg)
                        print(json.dumps(dict(arm=arm, planned=len(cfg["sections"]), stored=len(rows),
                            api_failed=sum(runner.is_api_failure(row) for row in rows.values()))))
            if args.action == "check":
                check_pair()
            elif args.action == "compare":
                compare()


if __name__ == "__main__":
    from src.pretest_logging import run_logged
    run_logged(Path(__file__))
