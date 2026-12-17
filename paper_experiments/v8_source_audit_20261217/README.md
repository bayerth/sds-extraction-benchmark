# Source review of all 44 changed v8 Fact F1 cases

Scope is the change from v7 to v8 on the frozen 5,841-receipt snapshot. The audit evaluates the changed credit and penalties. Unchanged claims, other metrics, the optional key-repair experiment and subsequent hosted receipts are outside its scope. It is an in-sample, AI-assisted source review. No independent human adjudication is claimed.

Run from the repository root with the archived PDFs and receipts available.

```sh
a=paper_experiments/v8_source_audit_20261217
.venv/bin/python "$a/replay.py"
.venv/bin/python "$a/review.py"
.venv/bin/python "$a/adjudicate.py"
(cd "$a" && shasum -a 256 -c checksums.sha256)
```

- replay.json preserves raw parsed objects, transformed predictions, original paths in each score and receipt, PDF and reference hashes. The source ledger determines audit IDs 1–44. They are distinct from inference sequence numbers.
- matches.csv lists all 280 incremental occurrences across 161 distinct document, reference path and text combinations. Existing 22 ° C hits in three answers are cancelled before counting. Each new occurrence traces to a previous unmatched prediction and an exact compact-text match on its assigned original PDF page. Alignment uses Unicode compatibility, whitespace, apostrophe/dash typography and line-break handling. Two explicit typography exceptions handle the Linde supplier apostrophe and the printed Roth vapour-air hyphen. No fuzzy matches contribute to the count.
- Pages are one-based PDF indices. review.py records reviewed page and section assignments. Scope was checked using surrounding headings, page transitions, model fields and qualifiers. Selected page regions were viewed visually. Where identical text occurs twice, paths distinguish the occurrences. One Roche safe-handling passage is reassigned by the inherited projection from Handling_and_Storage according to its retained child heading. Repeated predictions are not duplicate source credit.
- cases.csv reports the adjudication and original receipt per case. The four additional changes to context-conflict counts are recorded separately. A verified unit can be part of a longer sentence. One source assertion can produce multiple units, particularly around abbreviations. The checks establish support for the changed matches, not overall correctness of each answer or the entire reference.
