# Thematic scorer v7: optional-null Passage metadata

Evaluation-only overlay on GT R2-r5. Treat explicit JSON null in the ten optional
Passage metadata keys as omitted before heading-derived scope. Retain raw schema
validity, required Text, literal strings, other fields and meaningful qualifiers.
No generation, schema, GT, prompt or YAML changes.

840 immutable E4B/Carbon/GPT-Sol answers evaluated. Read [REPORT.md](REPORT.md),
`summary.json`, `changed_cases.json` and `verification.json` first.

```sh
.venv/bin/python paper_experiments/thematic_r2_r5_scorer_v7_20261212/verify.py
.venv/bin/python -m unittest discover -s paper_experiments/thematic_r2_r5_scorer_v7_20261212 -p 'test_*.py'
```

Import this revision's scorer or call `runtime.install_evaluation()` explicitly
for future offline evaluations. Generation launchers remain frozen. Creation
scripts refuse existing outputs; do not recreate artifacts in this sealed folder.
Use a fresh output directory for another edition. All historical releases and
existing result-named Markdown files are SHA-256 protected. No model calls.
