"""Replay the completed MLX run with the frozen v7 metrics and audit pair invariants."""

from datetime import datetime
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from paper_experiments.thematic_e4b_mlx_reasoning_20261215 import run as mlx


def collect():
    m, sol = mlx.m, mlx.sol
    cases = {}
    specs = mlx.gguf.controls()
    for mode, effort in mlx.CONDITIONS:
        cfg = mlx.load(mode, effort)
        paths = mlx.previous.paths(cfg)
        assert paths.keys() == mlx.previous.keys(cfg)
        for (doc, theme), path in sorted(paths.items()):
            raw = json.loads(path.read_bytes())
            mlx.check_row(raw, effort)
            spec = specs[mode, doc, theme]
            assert raw["prompt_sha1"] == spec["prompt"] and not raw["example_sources"]
            assert raw["prompt_layout"] == "system-v1" and not raw["structured_output"]
            with patch.object(sol.batch, "MODEL", mlx.MODEL):
                row = sol.score(dict(mode=mode, strategy="ZS", doc=doc, theme=theme,
                                     source=m.relative(path), sha=m.runtime.sha(path)))
            runtime = raw["model_runtime"]
            observation = runtime.get("overnight_request") or {}
            cases.setdefault((mode, doc, theme), {})[effort] = dict(
                row, effort=effort, seconds=raw["latency_s"], timestamp=raw["timestamp"],
                input_chars=raw["input_chars"], text_conversion=raw["text_conversion"],
                load_config=runtime["load_config"], section_start=observation.get("section_31b_at_start"),
                section_end=observation.get("section_31b_at_end"), reference_facts=row["tp"]+row["fn"])
    assert len(cases) == 220
    rows, differences = [], []
    for (mode, doc, theme), arms in cases.items():
        low, none = arms["low"], arms["none"]
        for field in ("prompt", "input_chars", "text_conversion"):
            assert low[field] == none[field], (field, mode, doc, theme)
        consistent = low["reference_facts"] == none["reference_facts"]
        if not consistent:
            differences.append(dict(mode=mode, doc=doc, theme=theme, low_facts=low["reference_facts"],
                                    none_facts=none["reference_facts"], low_f1=low["fact"], none_f1=none["fact"]))
        for row in (low, none):
            row["load_matches_low"] = row["load_config"] == low["load_config"]
            row["consistent_reference_fact_count"] = consistent
            rows.append(row)
    assert all(r["reasoning_tokens"] > 0 if r["effort"] == "low" else r["reasoning_tokens"] == 0 for r in rows)
    return rows, differences


def main():
    mlx.verify_manifest()
    rows, differences = collect()
    results = mlx.paired.tables(rows)
    consistent = mlx.paired.tables([r for r in rows if r["consistent_reference_fact_count"]])
    results["reference_count_differences"] = differences
    results["sensitivity"] = consistent["contrasts"]
    text = mlx.paired.render(results).replace(
        "All 220 new requests used reasoning `none` on Gemma 4 E4B GGUF Q4_K_M and were paired with the 220 archived R4 Zero-shot `low` responses.",
        "Both fresh Zero-shot arms ran on the same Gemma 4 E4B MLX 4-bit variant. Each mode contains 110 responses per effort.").replace(
        "the archived controls", "the fresh MLX Low controls").replace("All new responses recorded zero reasoning tokens.",
        "All 220 None responses recorded zero reasoning tokens and all 220 Low responses reported positive counts.")
    text += ("\n## Scorer v7 reference-count sensitivity\n\n"
             "The original v7 outputs are reported for every pair. In the Linde CO₂ image classification case, the legacy four-theme "
             "adapter treats the regulatory-framework string list as records when the prediction supplies a list of objects. "
             "The same reference therefore contributes six facts under None and five under Low. This scorer behavior caused the frozen runner's "
             "post-run pairing assertion to fail. The offline replay verifies matching inputs and retains the original scores. "
             "An additional calculation excludes that pair.\n\n")
    for row in consistent["contrasts"]:
        if row["metric"] == "fact" and row["group"] in ("Images", "All"):
            text += (f"- {row['group']}, {row['n']} defined pairs. None minus Low {row['delta']:+.2f} pp "
                     f"[{row['low']:+.2f}, {row['high']:+.2f}].\n")
    out = mlx.REPORT
    out.mkdir(exist_ok=True)
    files = {r["source"]: r["sha"] for r in rows}
    with patch.object(mlx.sol, "REPORT", out):
        for name, data in results.items():
            mlx.sol.save(name + ".csv", data)
        text += "\n[Case ledger](cases.csv) · [Contrasts](contrasts.csv) · [By SDS](by_doc.csv) · [By theme](by_theme.csv) · [Sensitivity](sensitivity.csv) · [Evidence hashes](sources.json).\n"
        (out / "README.md").write_text(text)
        included = (mlx.MANIFEST, mlx.MANIFEST.with_suffix(".sha256"), mlx.gguf.CONTROLS, Path(mlx.__file__),
                    Path(__file__), out / "README.md", *out.glob("*.csv"))
        files.update({mlx.m.relative(p): mlx.m.runtime.sha(p) for p in included})
        mlx.sol.batch.write_json(out / "sources.json", files)
        mlx.sol.archive(files)
    last = max(datetime.fromisoformat(r["timestamp"]) for r in rows)
    heading = f"## {last.astimezone().date()} — E4B MLX thematic Zero-shot None/Low completed"
    result = mlx.m.relative(out)
    journal_text = text.split("\n\n", 1)[1]
    for path in out.glob("*.csv"):
        journal_text = journal_text.replace(f"]({path.name})", f"]({result}/{path.name})")
    journal_text = journal_text.replace("](sources.json)", f"]({result}/sources.json)")
    by_mode = {r["mode"]:r for r in results["summary"]}
    short = (f"All 440 MLX responses were present. None minus Low changed mean fact F1 by "
             f"{by_mode['Text']['fact_delta']:+.2f} pp on PyMuPDF and {by_mode['Images']['fact_delta']:+.2f} pp on page images. "
             "The offline v7 replay reports the Linde reference-count sensitivity without any generation or metric changes.")
    for name, body in (("PAPER_JOURNAL.md", journal_text), ("PROJECT_JOURNAL.md", short)):
        target = mlx.ROOT / name
        if heading not in target.read_text():
            with target.open("a") as stream:
                stream.write(f"\n{heading}\n\n{body.rstrip()}\n\n[Report and evidence]({result}/README.md).\n")
    print(out / "README.md")


if __name__ == "__main__":
    from fcntl import flock, LOCK_EX, LOCK_NB
    with (mlx.OUT / ".local.lock").open("a") as lock, patch("socket.socket.connect", side_effect=RuntimeError("Evaluation is offline")):
        flock(lock, LOCK_EX | LOCK_NB)
        main()
