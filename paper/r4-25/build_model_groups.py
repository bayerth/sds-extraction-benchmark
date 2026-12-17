"""Repeat the exploratory R4-25 S9 comparisons separately for each model."""
from theme_labels import theme_label
from math import fsum, isclose

from build_document_groups import DATA, ROOT, META, METRICS, STORAGE, cases, compare, holm, read, save


MODELS = ("Carbon", "Sol", "31B", "Qwen4", "E4B")


def render_tables(documents, results):
    def write(stem, lines):
        (ROOT / "data" / f"model-{stem}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def row(*values):
        return " & ".join(map(str, values)) + r" \\"

    tests = {(r["model"], r["family"], r["metric"], r["contrast"]): r for r in results}
    assert len(tests) == len(results) == 70
    language, numbering = "DE-EN", "numbered-unnumbered"

    def stats(test):
        return (f"${test['delta_pp']:+.2f}$", f"{test['p']:.3f}", f"{test['p_holm']:.3f}")

    lines = []
    for contrast, label in [(language, "German vs. English"), (numbering, "Numbered vs. unnumbered")]:
        if lines:
            lines.append(r"\midrule")
        for model in MODELS:
            r = tests[model, "primary", "fact", contrast]
            lines.append(row(label if model == MODELS[0] else "", model, f"{r['first_pct']:.2f}",
                             f"{r['second_pct']:.2f}", *stats(r)))
    write("groups", lines)

    lines = []
    scores = {(r["doc"], r["model"]): r["fact"] for r in documents}
    for doc, (lang, numbered) in META.items():
        supplier = doc.removesuffix("_T906").split("_")[-1]
        lines.append(row(supplier, lang, "Yes" if numbered else "No",
                         *(f"{scores[doc, m]:.2f}" for m in MODELS)))
    write("documents", lines)

    extra = [("Content F1", "secondary", "content", language, numbering),
             ("Projected EM", "secondary", "exact", language, numbering),
             ("Schema validity", "secondary", "valid", language, numbering)]
    checks = [("Restricted groups", "sensitivity", "fact", "DE-EN_numbered_only",
               "numbered-unnumbered_EN_only"),
              ("Omit " + theme_label(STORAGE), "sensitivity", "fact_common", language, numbering),
              ("Weight by target", "case_weighted", "fact", language, numbering)]
    for name, blocks in [("secondary", extra), ("checks", checks)]:
        lines = []
        for label, family, metric, left, right in blocks:
            if lines:
                lines.append(r"\midrule")
            for model in MODELS:
                lines.append(row(label if model == MODELS[0] else "", model,
                                 *stats(tests[model, family, metric, left]),
                                 *stats(tests[model, family, metric, right])))
        write(name, lines)


def main():
    rows = cases()
    documents, results = [], []
    all_docs = list(META)
    de = [d for d in META if META[d][0] == "DE"]
    en = [d for d in META if d not in de]
    numbered = [d for d in META if META[d][1]]
    main_tests = [("DE-EN", all_docs, de), ("numbered-unnumbered", all_docs, numbered)]
    restricted = [("DE-EN_numbered_only", numbered, de),
                  ("numbered-unnumbered_EN_only", en, [d for d in en if d in numbered])]
    reference = {(r["model"].removesuffix(" lokal"), r["group"]): r for r in read("by_doc.csv")}
    for model in MODELS:
        scores = {m: {} for m in (*METRICS, "fact_common")}
        for doc, (lang, has_numbers) in META.items():
            subset = [r for r in rows if r["model"] == model and r["doc"] == doc]
            assert len(subset) == 66
            for m in METRICS:
                scores[m][doc] = [r[m] for r in subset if r[m] is not None]
            common = [r["fact"] for r in subset if r["theme"] != STORAGE]
            assert len(common) == 60 and None not in common
            scores["fact_common"][doc] = common
            means = {m: fsum(s[doc]) / len(s[doc]) for m, s in scores.items()}
            ref = reference[model, doc]
            assert int(ref["defined"]) == len(scores["fact"][doc])
            for m, col in [("fact", "fact"), ("content", "content"), ("valid", "rate")]:
                assert isclose(means[m], float(ref[col]), abs_tol=1e-8)
            documents.append(dict(model=model, doc=doc, language=lang, numbered=has_numbers,
                                  n=len(subset), defined=len(scores["fact"][doc]), **means))

        def append_tests(family, metric, tests, weighted=False):
            for label, docs, first in tests:
                stats = compare(scores[metric], docs, first, weighted)
                results.append(dict(model=model, family=family, metric=metric, contrast=label, **stats))

        for m in METRICS:
            append_tests("primary" if m == "fact" else "secondary", m, main_tests)
        append_tests("sensitivity", "fact", restricted)
        append_tests("sensitivity", "fact_common", main_tests)
        append_tests("case_weighted", "fact", main_tests, True)

    for family, count in [("primary", 10), ("secondary", 30)]:
        family_tests = [r for r in results if r["family"] == family]
        assert len(family_tests) == count
        holm(family_tests)
    # One additional exploratory family covers all six S17 checks per model.
    checks = [r for r in results if r["family"] in ("sensitivity", "case_weighted")]
    assert len(checks) == 30
    holm(checks)
    # Each average of five model means must reproduce the published group mean.
    for ref in read("document_contrasts.csv"):
        group = [r for r in results if all(r[k] == ref[k] for k in ("family", "metric", "contrast"))]
        assert len(group) == 5
        for col in ("first_pct", "second_pct", "delta_pp"):
            assert isclose(fsum(r[col] for r in group) / 5, float(ref[col]), abs_tol=1e-8)
    save(DATA, "model_documents.csv", documents)
    save(DATA, "model_contrasts.csv", results)
    render_tables(documents, results)


if __name__ == "__main__":
    main()
