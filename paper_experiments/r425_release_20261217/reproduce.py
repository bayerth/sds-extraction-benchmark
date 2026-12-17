"""Verify the R4-25 release and rebuild in a temporary directory, using no providers."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

import pymupdf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = HERE.relative_to(ROOT)
PAPER = Path("paper/r4-25")
V8 = "paper_experiments/thematic_r2_r5_scorer_v8_20261217"
VERIFY = "paper_experiments/thematic_manuscript_r4_20261213/verify_release.py"
INPUTS = {"position_anchors.csv", "position_pilot.csv", "property-fp-audit.csv"}
PROOFS = {"R4-25": 25, "Supplement-R4-25": 34}
BUILDERS = [
    "build_comparisons", "build_comparison_tables", "build_v8_supplement", "build_results", "build_agreement",
    "build_pooled_comparisons", "build_document_groups", "build_model_groups",
    "build_position", "check_property_audit",
]
ENV = {k: v for k, v in os.environ.items()
       if not k.startswith(("PYTHON", "SDS_", "OPENAI_"))}


def run(cwd, *cmd):
    print("Running", *cmd[1:], flush=True)
    subprocess.run(cmd, check=True, cwd=cwd, env=ENV)


def prepare(work):
    outputs = []
    for name in (ROOT / "R4_GITHUB_FILES.txt").read_text().splitlines():
        p = Path(name)
        if p.parent == PAPER / "data" or (p.parent == PAPER / "evidence" and p.name not in INPUTS):
            outputs.append(p)
        elif p not in [PAPER / (s + ".pdf") for s in PROOFS]:
            (work / p).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / p, work / p)
    (work / PAPER / "data").mkdir()
    return outputs


def check_inline_tables(work):
    folder = work / PAPER
    manuscript = (folder / "R4-25.tex").read_text()
    tables = ("panel-e-overview", "r4-resources", "panel-a-e-themes", "changes", "adjusted-overview")
    for number, name in enumerate(tables, start=5):
        rows = (folder / "data" / (name + ".tex")).read_text()
        block = f"    % Begin Table {number} rows\n{rows}    % End Table {number} rows\n"
        assert manuscript.count(block) == 1, f"Table {number} differs from data/{name}.tex"
    print("Inline Tables 5–9 match the generated rows", flush=True)


def typeset(work, name, pages):
    folder = work / PAPER
    cmd = ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"]
    result = subprocess.run(cmd, cwd=folder, env=ENV, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    if result.returncode:
        print(result.stdout[-3000:])
        result.check_returncode()
    log = (folder / (name + ".log")).read_text(errors="replace")
    for problem in ("undefined references", "undefined citations", "multiply defined", "Overfull"):
        assert problem not in log, (name, problem)
    with pymupdf.open(folder / (name + ".pdf")) as new, pymupdf.open(ROOT / PAPER / (name + ".pdf")) as old:
        assert len(new) == len(old) == pages
        changed = []
        for i, page in enumerate(new):
            if page.get_pixmap(dpi=120).digest != old[i].get_pixmap(dpi=120).digest:
                changed.append(i + 1)
        assert not changed, (name, "pages rendered differently", changed)
    print(name, pages, "pages match at 120 dpi", flush=True)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    py = (sys.executable, "-B")
    run(ROOT, *py, VERIFY)
    with tempfile.TemporaryDirectory(prefix="r425-") as directory:
        work = Path(directory)
        outputs = prepare(work)
        run(work, *py, "-m", "unittest", "discover", "-s", V8, "-p", "test_v8.py")
        for script in [TOOLS / "score.py"] + [PAPER / (s + ".py") for s in BUILDERS]:
            run(work, *py, TOOLS / "offline.py", script)
        differences = [str(p) for p in outputs if not (work / p).is_file()
                       or (work / p).read_bytes() != (ROOT / p).read_bytes()]
        assert not differences, differences
        print(len(outputs), "derived files reproduced byte for byte", flush=True)
        check_inline_tables(work)
        for name, pages in PROOFS.items():
            typeset(work, name, pages)


if __name__ == "__main__":
    main()
