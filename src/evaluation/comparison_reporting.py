"""Console and file summaries of selected evaluation requests and field outcomes."""
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from src.evaluation.field_evaluation import EVALUATION_POLICY, DIAGNOSTIC_COUNTS, diagnostic_metrics
from src.structured_output import raw_validation_statistics


CONFIG_KEYS = ("model", "strategy", "section", "mode", "prompt_variant", "prompt_layout", "output_mode")


def summarize_runs(rows):
    """Pool fields within a variant; retain document and request denominators."""
    names = ("n_fields", "successful_fields", "exact_matches", "TP", "TN", "PC", "FN", "FP", "WV", "missing_fields", "missing_empty_fields")
    totals = {name: sum(row.get(name, 0) for row in rows) for name in names}
    total = totals["n_fields"]
    times = [r["latency_s"] for r in rows if isinstance(r.get("latency_s"), (int, float))
             and math.isfinite(r["latency_s"])]
    diagnostics = diagnostic_metrics({name: sum(row.get(name, 0) for row in rows) for name in DIAGNOSTIC_COUNTS})
    return dict(totals, **diagnostics, **raw_validation_statistics(rows), documents=len({r["doc_id"] for r in rows}), requests=len(rows),
                accuracy=totals["successful_fields"] / total if total else None,
                exact_rate=totals["exact_matches"] / total if total else None,
                pc_rate=totals["PC"] / total if total else None,
                mean_latency=statistics.fmean(times) if times else None,
                schema_invalid=sum(bool(r.get("schema_errors")) for r in rows))


def aggregate(requests, fields, by_document):
    keys = CONFIG_KEYS + (("doc_id",) if by_document else ())
    groups = defaultdict(lambda: {"requests": [], "counts": Counter()})
    for request in requests:
        groups[tuple(request.get(key, "prompt" if key == "output_mode" else "") for key in keys)]["requests"].append(request)
    for field in fields:
        counts = groups[tuple(field.get(key, "prompt" if key == "output_mode" else "") for key in keys)]["counts"]
        counts[field["outcome"]] += 1
        counts["exact_matches"] += field["exact_match"]
        counts["missing_fields"] += field.get("missing_field", 0)
        counts["missing_empty_fields"] += field.get("missing_empty_field", 0)
    rows = []
    for key, group in sorted(groups.items()):
        counts, selected = group["counts"], group["requests"]
        total = sum(counts[name] for name in ("TP", "TN", "FN", "FP", "WV", "PC"))
        correct = counts["TP"] + counts["TN"]
        diagnostics = diagnostic_metrics({name: sum(row.get(name, 0) for row in selected) for name in DIAGNOSTIC_COUNTS})
        rows.append(dict(zip(keys, key), **diagnostics, **raw_validation_statistics(selected), documents=len({r["doc_id"] for r in selected}),
            requests=len(selected), repetitions=sorted({r["repetition"] for r in selected}),
            api_failures=sum(r["api_failure"] for r in selected),
            schema_failures=sum(r["schema_failure"] for r in selected),
            missing_references=sum(not r["has_ground_truth"] for r in selected),
            **{name: counts[name] for name in ("TP", "TN", "FN", "FP", "WV", "PC", "exact_matches", "missing_fields", "missing_empty_fields")},
            n_fields=total, correct_fields=correct, accuracy=correct / total if total else None))
    return rows


def table(rows, by_document):
    columns = [("Model", "model"), ("Strategy", "strategy"), ("Section", "section")]
    if by_document:
        columns.append(("Document", "doc_id"))
    columns += [("Mode", "mode"), ("Prompt", "prompt_variant"), ("Layout", "prompt_layout"), ("Output", "output_mode"),
                ("Docs", "documents"), ("Requests", "requests"),
                ("API errors", "api_failures"), ("Schema errors", "schema_failures"),
                ("Missing GT", "missing_references"), ("Missing fields", "missing_fields"),
                *[(name, name) for name in ("TP", "TN", "FN", "FP", "WV", "PC")],
                ("Correct", "correct"), ("Accuracy", "percentage"), ("Exact", "exact")]
    lines = ["| " + " | ".join(label for label, _ in columns) + " |",
             "| " + " | ".join("---" for _ in columns) + " |"]
    for row in rows:
        values = dict(row, correct=f"{row['correct_fields']}/{row['n_fields']}",
                      exact=f"{row['exact_matches']}/{row['n_fields']}",
                      percentage=f"{row['accuracy']:.1%}" if row["accuracy"] is not None else "n/a")
        lines.append("| " + " | ".join(str(values[key]).replace("|", "\\|").replace("\n", " ")
                                        for _, key in columns) + " |")
    return "\n".join(lines)


def macro_and_paired(runs):
    """Macro sections within documents, then documents; pair successful request keys."""
    groups = defaultdict(list)
    for row in runs:
        groups[(row["model"], row.get("prompt_layout", ""), row.get("prompt_variant", "baseline"),
                row.get("structured_output", False))].append(row)

    def summary(rows):
        docs = defaultdict(lambda: defaultdict(list))
        for row in rows:
            docs[row["doc_id"]][row["section"]].append(row["accuracy"])
        doc_values = [statistics.fmean(statistics.fmean(values) for values in sections.values())
                      for sections in docs.values()]
        return dict(summarize_runs(rows), macro_document_section_accuracy=statistics.fmean(doc_values) if doc_values else None,
                    macro_request_accuracy=statistics.fmean(r["accuracy"] for r in rows) if rows else None,
                    sections=sorted({r["section"] for r in rows}),
                    modes=sorted({r["mode"] for r in rows}), strategies=sorted({r["strategy"] for r in rows}))

    def label(key):
        return dict(zip(("model", "prompt_layout", "prompt_variant", "structured_output"), key))

    macro = [dict(label(k), **summary(rows)) for k, rows in sorted(groups.items())]
    strata = defaultdict(dict)
    ambiguous_strata = set()
    for k, rows in groups.items():
        index = {}
        for row in rows:
            request_key = tuple(row[name] for name in ("doc_id", "section", "mode", "strategy", "repetition"))
            if request_key in index:
                ambiguous_strata.add(k[:2])
            index[request_key] = row
        strata[k[:2]][k] = index
    paired = []
    for _, variants in sorted(strata.items()):
        if next(iter(variants))[:2] in ambiguous_strata:
            for k, index in sorted(variants.items()):
                paired.append(dict(label(k), excluded_successful_requests=len(index),
                    pairing_available=False, pairing_warning="Duplicate request identities/schema revisions; no paired score computed",
                    **summary([])))
            continue
        common = set.intersection(*(set(index) for index in variants.values()))
        for k, index in sorted(variants.items()):
            paired.append(dict(label(k), pairing_available=True, excluded_successful_requests=len(index) - len(common),
                               **summary([index[item] for item in sorted(common)])))
    return macro, paired


def write_comparison(requests, fields, output_dir, match_threshold, *, runs=None, policy=EVALUATION_POLICY):
    macro, paired = macro_and_paired(runs or [])
    report = dict(evaluation_policy=policy, scope="total", match_threshold=match_threshold,
                  method=("Missing keys are FN, including empty references. Correct = TP + TN; PC = a nonempty correct subset; "
                    "WV = wrong/additional predicted content. Explicit empty against empty is TN. "
                    "V3 uses one-to-one record alignment and ordered syntactically normalized exact matching; "
                    "legacy policy retains positional records and raw JSON exact matching. "
                    "Schema failures included; API failures and missing references excluded from field denominators. "
                    "See docs/evaluation_v3.md for normalization, alignment, diagnostics and denominators."),
                  macro_variants=macro, paired_variants=paired,
                  by_document=aggregate(requests, fields, True),
                  aggregated=aggregate(requests, fields, False),
                  result_paths=sorted({row["result_path"] for row in requests}))
    overview = ["## Prompt/output comparison", "",
                "Field accuracy and equal-document/equal-section macro; paired rows use only common successful request keys per model/layout.", "",
                "| Scope | Model | Prompt | Structured | Requests | Field accuracy | Macro doc/section | Mean s | Missing/extra records | Record F1 | Fact-unit F1 |",
                "|---|---|---|---|---:|---:|---:|---:|---|---:|---:|"]
    def fmt(value, percent=False):
        return "n/a" if value is None else f"{value:.1%}" if percent else f"{value:.2f}"
    for scope, selected in (("available", macro), ("paired", paired)):
        for row in selected:
            values = [scope, row["model"], row["prompt_variant"], row["structured_output"], row["requests"],
                      fmt(row["accuracy"], True), fmt(row["macro_document_section_accuracy"], True), fmt(row["mean_latency"]),
                      f"{row['missing_records']}/{row['extra_records']}", fmt(row["record_f1"], True), fmt(row["fact_f1"], True)]
            overview.append("| " + " | ".join(str(v).replace("|", "\\|") for v in values) + " |")
            if row.get("pairing_warning"):
                overview.append("\nPairing unavailable: " + row["pairing_warning"] + ".\n")
    text = "\n\n".join(["# Evaluation comparison", str(report["method"]), "\n".join(overview),
                          "## Per document", table(report["by_document"], True),
                          "## Aggregated", table(report["aggregated"], False)]) + "\n"
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "evaluation_comparison.md").write_text(text, encoding="utf-8")
    (destination / "evaluation_comparison.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    print(text)
    return report


def write_runs_markdown(path, runs):
    """Render the same selected runs as CSV, grouped into compact human tables."""
    path = Path(path)
    if not runs:
        path.unlink(missing_ok=True)
        return

    def escape(value):
        return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")

    def number(value, digits=1):
        return f"{value:.{digits}f}" if isinstance(value, (int, float)) and math.isfinite(value) else "—"

    def percentage(value):
        return number(100 * value) + " %" if value is not None else "—"

    groups = defaultdict(list)
    for row in runs:
        groups[tuple(row.get(key, "prompt" if key == "output_mode" else "—") for key in CONFIG_KEYS)].append(row)
    lines = ["# Auswertung einzelner Extraktionen", "",
             "Dieselbe Auswahl wie in `runs.csv`. API-Fehler und Ergebnisse ohne Referenz sind nicht enthalten. "
             "Die Auswahl hinsichtlich Schemafehlern entspricht dem jeweiligen Auswertungsordner.", "",
             "**Korrekt = TP + TN.** TP: vollständig korrekt; TN: korrekt leer; PC: teilweise korrekt, nur Auslassungen; "
             "FN: Schlüssel fehlt oder befüllter Referenzwert fehlt; Missing fields: fehlende Schlüssel (Teilmenge von FN); FP: Inhalt trotz leerer Referenz; WV: falscher/zusätzlicher Inhalt. "
             "PC zählt nicht zur strengen Accuracy. V3-Exakt prüft normalisierte Satzfolgen und Reihenfolge; "
             "Tabellen werden für TP unabhängig von der Position zugeordnet. Legacy-Exakt bleibt ein JSON-Vergleich. "
             "Zusätzliche Feldpfade können den Nenner erhöhen. Wiederholungen sind wie in der CSV nummeriert (ab 0). "
             "`—` bedeutet nicht verfügbar.", ""]
    summaries = {key: summarize_runs(rows) for key, rows in sorted(groups.items())}
    means = {}
    for name in ("accuracy", "exact_rate", "pc_rate", "mean_latency"):
        numeric_values: list[float] = []
        for summary in summaries.values():
            value = summary[name]
            if isinstance(value, (int, float)):
                numeric_values.append(float(value))
        means[name] = statistics.fmean(numeric_values) if numeric_values else None
    overview = ["## Gesamtübersicht", "",
                "Jede Variante (Modell × Strategie × Sektion × Modus × Prompt × Layout × Output) erhält gleiches Gewicht. "
                "Innerhalb einer Variante werden Feldzählungen über Dokumente und Wiederholungen summiert. "
                "Nicht verfügbare Kennzahlen gehen nicht in das jeweilige Mittel ein. "
                "Unterschiedliche Dokumentabdeckung kann den Vergleich beeinflussen; dies ist kein gepaarter Test.", "",
                "| Varianten | Dokumente (eindeutig) | Extraktionen | Ø Accuracy | Ø Exakt | Ø PC-Anteil | Ø Dauer/Extraktion (s) |",
                "|---:|---:|---:|---:|---:|---:|---:|",
                f"| {len(groups)} | {len({r['doc_id'] for r in runs})} | {len(runs)} | "
                f"{percentage(means['accuracy'])} | {percentage(means['exact_rate'])} | "
                f"{percentage(means['pc_rate'])} | {number(means['mean_latency'])} |", "",
                "### Varianten im Vergleich", "",
                "| Modell | Strategie | Sektion | Modus | Prompt | Layout | Output | Dokumente | Extraktionen | Korrekt | Accuracy | Exakt | PC | Ø Dauer (s) |",
                "|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key, summary in summaries.items():
        values = [*map(escape, key), summary['documents'], summary['requests'],
                  f"{summary['successful_fields']}/{summary['n_fields']}", percentage(summary['accuracy']),
                  f"{summary['exact_matches']}/{summary['n_fields']}", summary['PC'], number(summary['mean_latency'])]
        overview.append("| " + " | ".join(map(str, values)) + " |")
    # Put the overview first, followed by the legend and existing detail groups.
    lines = [lines[0], "", *overview, "", *lines[2:]]
    for key, rows in sorted(groups.items()):
        summary = summaries[key]
        model, strategy, section, mode, prompt, layout, output_mode = map(escape, key)
        lines += [f"## {model} · {section}", "",
                  f"**Modus:** {mode} · **Strategie:** {strategy} · **Prompt:** {prompt} · **Layout:** {layout} · **Output:** {output_mode}", "",
                  "**Bewertungsregel:** " + ", ".join(sorted({escape(r.get('evaluation_policy', 'nicht dokumentiert')) for r in rows})), "",
                  f"**Direkte JSON-/Schemakonformität:** {summary['raw_json_valid_results']}/{summary['raw_checked_results']} JSON; "
                  f"{summary['raw_schema_valid_results']}/{summary['raw_checked_results']} Schema (vor Reparatur; nur aufgezeichnete Prüfungen).", "",
                  f"**Tabellendiagnose:** {summary['matched_records']} zugeordnet, {summary['missing_records']} fehlend, "
                  f"{summary['extra_records']} zusätzlich; {summary['misplaced_record_candidates']} mögliche Fehlplatzierungen "
                  "(konservative Kandidaten, keine automatische Inhaltsgutschrift).", "",
                  "### Aggregation über alle Dokumente und Wiederholungen", "",
                  "| Dokumente | Extraktionen | Korrekt | Accuracy | Exakt | TP | TN | PC | FN | FP | WV | Missing fields | Extraktionen mit Schemafehlern |",
                  "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
                  "| " + " | ".join(map(str, [summary['documents'], summary['requests'],
                      f"{summary['successful_fields']}/{summary['n_fields']}", percentage(summary['accuracy']),
                      f"{summary['exact_matches']}/{summary['n_fields']}",
                      *[summary[name] for name in ('TP', 'TN', 'PC', 'FN', 'FP', 'WV', 'missing_fields')], summary['schema_invalid']])) + " |",
                  "", "### Detailergebnisse", "",
                  "| Dokument | Wdh. | Korrekt | Accuracy | Exakt | TP | TN | PC | FN | FP | WV | Missing fields | Schemafehler |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        ordered = sorted(rows, key=lambda r: (r["doc_id"], r["repetition"]))
        for row in ordered:
            total = row["n_fields"]
            accuracy = number(100 * row["accuracy"]) + " %" if total else "—"
            values = [escape(row["doc_id"]), row["repetition"], f"{row['successful_fields']}/{total}",
                      accuracy, f"{row['exact_matches']}/{total}",
                      *[row.get(name, 0) for name in ("TP", "TN", "PC", "FN", "FP", "WV", "missing_fields")],
                      row.get("schema_errors", 0)]
            lines.append("| " + " | ".join(map(str, values)) + " |")
        lines += ["", "### Verarbeitung und Aufwand", "",
                  "| Dokument | Wdh. | Parsing | Dauer (s) | Eingabetokens | Ausgabetokens | Kosten (USD) |",
                  "|---|---:|---|---:|---:|---:|---:|"]
        for row in ordered:
            values = [escape(row["doc_id"]), row["repetition"], escape(row.get("parse_status", "—")),
                      number(row.get("latency_s")), row.get("prompt_tokens", "—"),
                      row.get("completion_tokens", "—"), number(row.get("cost_usd"), 4)]
            lines.append("| " + " | ".join(map(str, values)) + " |")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
