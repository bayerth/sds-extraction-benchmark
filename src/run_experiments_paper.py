"""Section-aware paper plans. Run from the repository root."""
import argparse
import csv
import json
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sys
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paper_experiments.s01_canonical_check_20261209 import runtime as canonical
from paper_experiments.s01_canonical_rescore_20261209 import reporting_r2
from paper_experiments.s01_paper_gt_20261209 import scorer
from src import run_experiments as runner, run_experiments_r4 as r4, run_reporting
from src import sds_workflow as workflow

PLAN_DIR = ROOT / "configs/real-v3-r4-s01"
MANIFEST = PLAN_DIR / "manifest.json"
REPORT_FILES = ("runs.csv", "fact_based_runs.csv")


def load_plan(config):
    if r4.sha(MANIFEST) != MANIFEST.with_suffix(".sha256").read_text().strip():
        raise ValueError("Paper plan manifest checksum mismatch")
    manifest = json.loads(MANIFEST.read_text())
    path = Path(config).resolve()
    if str(path.relative_to(ROOT)) not in manifest["configs"]:
        raise ValueError("Select a model configuration from the paper plan")
    for filename, digest in manifest["files"].items():
        if r4.sha(ROOT / filename) != digest:
            raise ValueError(f"Paper plan checksum mismatch: {filename}")
    plan = yaml.safe_load(path.read_text())
    base = runner.load_config(ROOT / plan["base_config"])
    release = r4._check_config(base)
    if release != manifest["r4_release_sha256"]:
        raise ValueError("Unexpected R4 base release")
    contract = json.loads((ROOT / plan["section_01_contract"]).read_text())
    if (contract["section"], contract["evaluation_policy"], contract["fact_policy"]) != (
            scorer.SECTION, scorer.EVALUATION_POLICY, scorer.FACT_POLICY):
        raise ValueError("Section 01 evaluator and plan disagree")
    root = ROOT / plan["output_root"]
    # The native resume filename contains the example filenames. Keep each batch
    # homogeneous so lookup, saved answers and reports all use the printed pair.
    groups = {}
    for section in base["sections"]:
        prompt = contract["prompt_dir"] if section == scorer.SECTION else base["prompt_dir"]
        pair = tuple(row["filename"] for row in r4.selected_profile(prompt, section, "few-shot"))
        groups.setdefault((prompt, pair), []).append(section)
    parts = []
    for sections in groups.values():
        group = "-".join(s[:2] for s in sections)
        cfg = {**base, "config_file": str(path), "paper_manifest_sha256": r4.sha(MANIFEST),
               "sections": sections,
               "scientific_note": "Paper main plan with section-specific contracts. "
                                  "Full-document PyMuPDF and full-page image targets.",
               "versioned_evaluation": False, "extraction_dir": str(root / "raw" / group),
               "text_cache_dir": str(root / "text-cache"), "output_dir": str(root / "evaluations")}
        if group == "01":
            cfg.update({k: contract[k] for k in ("schema_dir", "ground_truth_dir", "prompt_dir",
                                                  "evaluation_policy", "wrong_value_as")})
            examples = Path(cfg["prompt_dir"]) / "few-shot"
            cfg.update(sds_example_dir=str(examples / "sds"),
                       ground_truth_example_dir=str(examples / "ground_truth"))
        for key in ("ground_truth_overrides", "example_ground_truth_overrides"):
            overrides = {s: files for s, files in manifest.get(key, {}).items() if s in sections}
            if overrides:
                cfg[key] = overrides
        parts.append(cfg)
    return parts


@contextmanager
def policy_runtime(cfg):
    """Use one field and fact policy for requests, run summaries and reports."""
    is_canonical = cfg["evaluation_policy"] == scorer.EVALUATION_POLICY
    policy = scorer if is_canonical else r4
    with ExitStack() as stack:
        original_specs = workflow.example_specs
        overrides = cfg.get("ground_truth_overrides", {})
        if overrides:
            base_load_gt = runner.load_gt

            def load_paper_gt(gt_dir, doc_id, section):
                source_id = doc_id.lower().removeprefix("sds_").removesuffix("__scanned")
                path = overrides.get(section, {}).get(source_id)
                if path:
                    return json.loads((ROOT / path).read_text(encoding="utf-8"))
                return base_load_gt(gt_dir, doc_id, section)

            stack.enter_context(patch.object(runner, "load_gt", load_paper_gt))
            stack.enter_context(patch.object(run_reporting, "load_gt", load_paper_gt))

        def example_specs(strategy, prompt_dir=workflow.PROMPT_DIR, example_files=None):
            if strategy == "few-shot":
                return r4.selected_profile(prompt_dir, cfg["sections"][0], strategy)
            return original_specs(strategy, prompt_dir, example_files)

        stack.enter_context(patch.object(workflow, "example_specs", example_specs))
        stack.enter_context(patch.multiple(runner, evaluate_fields=policy.evaluate_fields,
            evaluate_fact_based=policy.evaluate_fact_based, COMPLETE_SOURCE_TABLE_POLICY=policy.EVALUATION_POLICY,
            COMPLETE_SOURCE_TABLE_FACT_POLICY=policy.FACT_POLICY,
            EVALUATION_POLICIES=(*runner.EVALUATION_POLICIES, policy.EVALUATION_POLICY)))
        stack.enter_context(patch.object(run_reporting, "evaluate_fields", policy.evaluate_fields))
        extractor = canonical.CanonicalExtractor if is_canonical else r4.SourceReviewExtractor
        example_overrides = cfg.get("example_ground_truth_overrides", {})
        if example_overrides:
            original_examples = extractor._few_shot_examples

            def paper_examples(self, section, target_pdf, logger):
                examples = original_examples(self, section, target_pdf, logger)
                for index, (name, source, _) in enumerate(examples):
                    path = example_overrides.get(section, {}).get(name)
                    if path:
                        reference = ROOT / path
                        answer = json.loads(reference.read_text(encoding="utf-8"))
                        if workflow.validate(answer, workflow.load_schema(section, self.schema_dir)):
                            raise ValueError(f"Invalid paper example: {reference}")
                        examples[index] = (name, source, json.dumps(answer, ensure_ascii=False))
                        self.example_sources[index]["ground_truth_sha256"] = r4.sha(reference)
                return examples

            stack.enter_context(patch.object(extractor, "_few_shot_examples", paper_examples))
        stack.enter_context(patch.object(workflow, "SDSExtractor", extractor))
        if is_canonical:
            stack.enter_context(patch.object(workflow, "validate", canonical.validate))
            # The frozen reporting adapter installs process-wide hooks. Restore them
            # when leaving this part so R4 retains its own summary semantics.
            for name in ("_empty_statistics", "_field_statistics", "diagnostic_metrics"):
                stack.enter_context(patch.object(run_reporting, name, getattr(run_reporting, name)))
            stack.enter_context(patch.object(reporting_r2, "_installed", False))
            reporting_r2.install()
        yield


def evaluate_part(cfg, output, native_evaluate):
    for section in cfg["sections"]:
        native_evaluate({**cfg, "sections": [section], "output_dir": str(output / section[:2])})


def combine_reports(output, sections):
    for name in REPORT_FILES:
        rows = []
        for section in sections:
            path = output / section[:2] / name
            if path.exists():
                with path.open(newline="") as stream:
                    rows.extend(csv.DictReader(stream))
        if rows:
            with (output / name).open("x", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
                writer.writeheader()
                writer.writerows(rows)


def execute(action, parts):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = Path(parts[0]["output_dir"]) / stamp
    native_evaluate = runner.evaluate
    for cfg in parts:
        # Standalone evaluation also verifies any existing raw/config binding.
        r4._bind_extraction({**cfg, "dry_run": action == "evaluate"}, cfg["paper_manifest_sha256"])
    for cfg in parts:
        with policy_runtime(cfg):
            if action == "run":
                with patch.object(runner, "evaluate", lambda current: evaluate_part(current, output, native_evaluate)):
                    runner.run({**cfg, "output_dir": str(output)})
            else:
                evaluate_part(cfg, output, native_evaluate)
    combine_reports(output, sorted(s for cfg in parts for s in cfg["sections"]))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "evaluate"))
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    runner.logger = runner.get_console_logger(__name__, level="INFO")
    parts = load_plan(args.config)
    if args.action == "run":
        runner.load_dotenv(ROOT / ".env", override=False)
    print(execute(args.action, parts))


if __name__ == "__main__":
    main()
