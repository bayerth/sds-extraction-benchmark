"""Reproduce the Panel D and S6 CSVs from archived responses in a portable release."""

import csv
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paper_experiments.thematic_e4b_mlx_reasoning_20261215 import (
    evaluate_completed as mlx_replay,
)

mlx = mlx_replay.mlx
gemma = mlx.paired.gemma
sol = gemma.sol


def verify_tables(report, tables):
    for name, rows in tables.items():
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        path = report / (name + ".csv")
        if buffer.getvalue().encode() != path.read_bytes():
            raise ValueError(f"Regenerated CSV differs: {path}")


def panel_d():
    models = {}
    paired = ROOT / "paper_experiments/thematic_paired_20261215/cases.csv"
    for model in ("E4B", "31B"):
        index = (
            gemma.read(gemma.REPORT / "cases.csv")
            if model == "31B"
            else [r for r in gemma.read(paired) if r["model"] == model]
        )
        rows = []
        for record in index:
            with patch.object(sol.batch, "MODEL", gemma.m.LOCAL[model]):
                row = sol.score(record)
            raw = json.loads((ROOT / row["source"]).read_bytes())
            assert row["prompt"] == record["prompt"]
            for field in ("tp", "fp", "fn", "valid"):
                assert row[field] == int(record[field])
            overlap = raw["model_runtime"].get("overnight_request") or {}
            new = row["source"].startswith("real_runs/thematic-matrix-r4-20261213/")
            rows.append(
                dict(
                    row,
                    origin="new" if new else "archived",
                    seconds=raw["latency_s"],
                    section_start=overlap.get("section_31b_at_start"),
                    section_end=overlap.get("section_31b_at_end"),
                    timestamp=raw["timestamp"],
                )
            )
        models[model] = rows
    models.update({model: gemma.load_hosted(model, {}) for model in ("Sol", "Carbon")})
    verify_tables(gemma.REPORT, gemma.evaluate(models))


def supplement_s6():
    rows, differences = mlx_replay.collect()
    tables = mlx.paired.tables(rows)
    consistent = [r for r in rows if r["consistent_reference_fact_count"]]
    tables["sensitivity"] = mlx.paired.tables(consistent)["contrasts"]
    tables["reference_count_differences"] = differences
    verify_tables(mlx.REPORT, tables)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so validation checks remain active.")
    with patch("socket.socket.connect", side_effect=RuntimeError("Offline replay")):
        panel_d()
        supplement_s6()
    print(
        "Panel D and S6 reproduced from stored responses, all 12 CSV files byte-identical."
    )
