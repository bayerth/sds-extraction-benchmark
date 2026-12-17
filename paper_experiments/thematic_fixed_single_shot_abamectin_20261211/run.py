"""One fixed-single-shot thematic request; only 'run' uses the endpoint."""
import argparse
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from paper_experiments.thematic_r2_seven_runs_20261211 import protocol
from paper_experiments.thematic_v31_paper_low_20261209.gemma_e4b_gguf_q4.quantization import verify_selection
from src.experiment_protocol import run_protocol

runtime = protocol.base
workflow = runtime.workflow
runner = runtime.runner
DEMO = ROOT / "prompts/thematic/fixed-single-shot-draft/demonstration.json"
EXAMPLE_NAME = "fictional-equipment-inspection.pdf"


def render_demo():
    demo = json.loads(DEMO.read_text())
    return (
        "# Fixed demonstration\n"
        "This fictional inspection example illustrates row ownership and how to "
        "distinguish explicit unavailability from an absent field. Use the example "
        "only to learn the extraction procedure. For the actual extraction, use "
        "the requested theme, target schema above, and TARGET SDS.\n\n"
        "## Example schema\n" + json.dumps(demo["schema"], ensure_ascii=False, indent=2)
        + "\n\n## Example source\n" + demo["source"]
        + "\n\n## Example output\n" + json.dumps(demo["output"], ensure_ascii=False, indent=2)
        + "\n\n# End of demonstration\n"
        "Extract the requested theme from the TARGET SDS. Return one JSON object "
        "using only keys defined by the target schema above."
    )


class SingleShotExtractor(workflow.SDSExtractor):
    def _few_shot_examples(self, section, target_pdf, logger):
        demo = json.loads(DEMO.read_text())
        self.example_sources = [{"filename": EXAMPLE_NAME, "kind": "synthetic_json",
                                 "sha256": runtime.sha(DEMO)}]
        return [(EXAMPLE_NAME, demo["source"], json.dumps(demo["output"], ensure_ascii=False))]


def build_prompt(schema, strategy="few-shot", examples=None, prompt_dir=None,
                 prompt_layout="system-v1", structured_output=False):
    if strategy != "few-shot" or not examples or len(examples) != 1:
        raise ValueError("This pilot requires exactly one fixed demonstration")
    baseline = runtime.build_prompt(schema, "zero-shot", None, prompt_dir,
                                    prompt_layout, structured_output)
    return baseline + "\n\n" + render_demo()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "status", "run"))
    args = parser.parse_args(argv)
    os.chdir(ROOT)
    path = HERE / "pilot.yaml"
    cfg = runner.load_config(path)
    cfg["config_file"] = str(path.relative_to(ROOT))
    runtime.verify()
    with protocol.serving("e4b"), patch.object(workflow, "build_prompt", build_prompt), patch.object(
        workflow, "SDSExtractor", SingleShotExtractor
    ):
        if args.action == "run":
            from dotenv import load_dotenv
            load_dotenv(ROOT / ".env", override=False)
            # Verify the bound config before making any endpoint calls.
            with run_protocol(cfg):
                verify_selection(cfg)
            runner.run(cfg)
        else:
            with run_protocol(cfg):
                if args.action == "check":
                    pdf, = runner.documents(cfg)
                    section, = cfg["sections"]
                    gt = runner.load_gt(cfg["ground_truth_dir"], pdf.stem, section)
                    ex = SingleShotExtractor(None, "lmstudio", "pymupdf", "few-shot",
                        schema_dir=cfg["schema_dir"], prompt_dir=cfg["prompt_dir"],
                        example_files=cfg["example_files"], write_text_cache=False,
                        text_cache_dir=cfg["text_cache_dir"])
                    prepared = ex.prepare_section_request(pdf, section)
                    assert gt is not None and not workflow.validate(gt, prepared["schema"])
                    demo = json.loads(DEMO.read_text())
                    assert not workflow.validate(demo["output"], demo["schema"])
                    assert prepared["system_message"].endswith(render_demo())
                    print("Verified one request, one schema-valid demonstration and the target reference. No endpoint calls.")
                else:
                    rows = [r for p in Path(cfg["extraction_dir"]).rglob("*.json")
                            if "parse_status" in (r := json.loads(p.read_bytes()))]
                    print(json.dumps({"planned": 1, "stored": len(rows),
                        "api_failed": sum(runner.is_api_failure(r) for r in rows)}))


if __name__ == "__main__":
    from src.pretest_logging import run_logged
    run_logged(Path(__file__))
