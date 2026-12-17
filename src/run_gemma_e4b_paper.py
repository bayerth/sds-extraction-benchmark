"""Run or evaluate the released section plan with the loaded E4B GGUF instance."""
import argparse

from dotenv import load_dotenv

from paper_experiments.thematic_v31_paper_low_20261209.gemma_e4b_gguf_q4.quantization import (
    verify_selection,
)
from src import run_experiments_paper as paper


def load_parts():
    parts = paper.load_plan(paper.PLAN_DIR / "gemma-4-e4b-real-none.yaml")
    for cfg in parts:
        model, = cfg["models"]
        if model["model"] != "google/gemma-4-e4b@q4_k_m":
            raise ValueError("The base E4B plan has changed. Check its model identity.")
        cfg["models"] = [{**model, "model": "gemma-4-e4b-gguf"}]
    return parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "evaluate"))
    args = parser.parse_args()
    paper.runner.logger = paper.runner.get_console_logger(__name__, level="INFO")
    parts = load_parts()
    if args.action == "run":
        load_dotenv(paper.ROOT / ".env", override=False)
        verify_selection(parts[0])
    print(paper.execute(args.action, parts))


if __name__ == "__main__":
    main()
