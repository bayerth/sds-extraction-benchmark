"""Exploratory document-level contrasts for the R4-25 main comparison."""
from theme_labels import theme_label
import csv
import hashlib
from itertools import combinations
from math import fsum, isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "evidence"
# Table 1, archived edition language and printed decimal subsection headings.
META = {
    "SDS_Acetone_DE-EN_Roth_T906": ("EN", True),
    "SDS_CarbonDioxide_EN_Linde": ("EN", True),
    "SDS_Chlorine_EN_Hach": ("EN", False),
    "SDS_Loctite406_DE_Henkel": ("DE", True),
    "SDS_EthanolBio_EN_Roche": ("EN", False),
    "SDS_Gasoline_EN_Phillips": ("EN", False),
    "SDS_Piryt_EN_AkzoNobel": ("EN", False),
    "SDS_SULFURIC_EN_Univar": ("EN", False),
    "SDS_Sodium_EN_Ricca": ("EN", True),
    "SDS_ecovio_PS1606_DE_BASF": ("DE", True),
}
STORAGE = "DE_TRGS_510_Storage_class"
METRICS = ("fact", "content", "exact", "valid")


def read(name):
    path = DATA / name
    print(name, hashlib.sha256(path.read_bytes()).hexdigest())
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(directory, name, rows):
    with (directory / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cases():
    # The EM file selects the main study, excluding the additional MLX runs.
    indexed = {}
    for r in read("cases.csv"):
        key = (r["model"].removesuffix(" lokal"), r["mode"],
               "ZS+CoT" if r["strategy"] == "CoT" else r["strategy"], r["doc"], r["theme"])
        assert key not in indexed
        indexed[key] = r
    result = []
    for e in read("projected-em-cases.csv"):
        key = tuple(e[k] for k in ("model", "input", "prompt", "doc", "theme"))
        r = indexed.pop(key)
        assert r["sha"] == e["sha256"] and r["doc"] in META
        assert bool(r["fact"]) == bool(r["content"]) == bool(int(e["defined_f1"]))
        assert r["fact"] or r["theme"] == STORAGE
        result.append(dict(model=e["model"], doc=e["doc"], theme=e["theme"],
                           fact=float(r["fact"]) if r["fact"] else None,
                           content=float(r["content"]) if r["content"] else None,
                           exact=100 * int(e["exact"]), valid=100 * int(r["valid"])))
    assert len(result) == 3300
    for row in read("panel-e-overview.csv"):
        if row["input"] != "All" or row["prompt"] != "All":
            continue
        group = [r for r in result if r["model"] == row["model"]]
        assert len(group) == 660
        for metric in METRICS:
            values = [r[metric] for r in group if r[metric] is not None]
            if metric in ("fact", "content"):
                assert len(values) == 624
                assert isclose(fsum(values) / len(values), float(row[metric]), abs_tol=1e-7)
            else:
                assert sum(values) == 100 * int(row[metric])
    return result


def compare(scores, docs, first, weighted):
    def mean(group):
        return fsum(fsum(scores[d]) for d in group) / sum(len(scores[d]) for d in group)

    if not weighted:
        scores = {d: [mean([d])] for d in docs}

    def means(group):
        return mean(group), mean([d for d in docs if d not in group])

    a, b = means(first)
    alternatives = [means(c) for c in combinations(docs, len(first))]
    extreme = sum(abs(x - y) >= abs(a - b) - 1e-10 for x, y in alternatives)
    return dict(n1=len(first), n2=len(docs) - len(first), first_pct=a, second_pct=b,
                delta_pp=a - b, extreme=extreme, total=len(alternatives),
                p=extreme / len(alternatives), p_holm="")


def holm(rows):
    running = 0.0
    for rank, row in enumerate(sorted(rows, key=lambda x: x["p"])):
        running = max(running, (len(rows) - rank) * row["p"])
        row["p_holm"] = min(1.0, running)


def render_tables(documents, results):
    def write(name, lines):
        (ROOT / "data" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    def row(*values):
        return " & ".join(map(str, values)) + r" \\"

    def values(test):
        return (f"{test['first_pct']:.2f}", f"{test['second_pct']:.2f}",
                f"${test['delta_pp']:+.2f}$", f"{test['p']:.3f}")

    labels = {"fact": "Fact F1", "content": "Content F1", "exact": "Projected EM",
              "valid": "Schema validity"}
    groups = {"DE-EN": "German vs. English", "numbered-unnumbered": "Numbered vs. unnumbered"}
    lines = []
    for contrast, label in groups.items():
        if lines:
            lines.append(r"\midrule")
        for metric, measure in labels.items():
            test, = [r for r in results if r["family"] in ("primary", "secondary")
                     and r["contrast"] == contrast and r["metric"] == metric]
            lines.append(row(label if metric == "fact" else "", measure, *values(test),
                             f"{test['p_holm']:.3f}"))
    write("document-groups.tex", lines)

    lines = []
    for test in results:
        if test["family"] in ("primary", "secondary"):
            continue
        if test["family"] == "case_weighted":
            scope = "Weight by defined targets"
        elif test["metric"] == "fact_common":
            scope = "Omit " + theme_label(STORAGE)
        elif test["contrast"].startswith("DE-EN"):
            scope = "Numbered SDSs only"
        else:
            scope = "English SDSs only"
        label = groups[test["contrast"].split("_")[0]]
        if lines and test["contrast"] == "DE-EN":
            lines.append(r"\midrule")
        lines.append(row(scope, label, f"{test['n1']} vs. {test['n2']}", *values(test)))
    write("document-checks.tex", lines)

    lines = []
    for d in documents:
        supplier = d["doc"].split("_")[-1] if d["doc"] != "SDS_Acetone_DE-EN_Roth_T906" else "Roth"
        lines.append(row(supplier, d["language"], "Yes" if d["numbered"] else "No",
                         d["defined"], *(f"{d[m]:.2f}" for m in (*METRICS, "fact_common"))))
    write("document-scores.tex", lines)


def main():
    rows = cases()
    all_docs = list(META)
    german = [d for d in META if META[d][0] == "DE"]
    numbered = [d for d in META if META[d][1]]
    english = [d for d in META if d not in german]
    tests = [("DE-EN", all_docs, german), ("numbered-unnumbered", all_docs, numbered)]
    restricted = [("DE-EN_numbered_only", numbered, german),
                  ("numbered-unnumbered_EN_only", english, [d for d in numbered if d in english])]
    scores = {}
    documents = []
    for d, (lang, has_numbers) in META.items():
        subset = [r for r in rows if r["doc"] == d]
        assert len(subset) == 330
        for m in METRICS:
            scores.setdefault(m, {})[d] = [r[m] for r in subset if r[m] is not None]
        scores.setdefault("fact_common", {})[d] = [r["fact"] for r in subset if r["theme"] != STORAGE]
        assert len(scores["fact_common"][d]) == 300
        documents.append(dict(doc=d, language=lang, numbered=has_numbers, n=len(subset),
                              defined=len(scores["fact"][d]),
                              **{m: fsum(s[d]) / len(s[d]) for m, s in scores.items()}))
    save(DATA, "documents.csv", documents)
    results = []
    for m in METRICS:
        for label, docs, first in tests:
            results.append(dict(family="primary" if m == "fact" else "secondary",
                                metric=m, contrast=label, **compare(scores[m], docs, first, False)))
    for family in ("primary", "secondary"):
        holm([r for r in results if r["family"] == family])
    for m, contrasts, weighted in [("fact", restricted, False), ("fact_common", tests, False),
                                   ("fact", tests, True)]:
        for label, docs, first in contrasts:
            results.append(dict(family="case_weighted" if weighted else "sensitivity",
                                metric=m, contrast=label, **compare(scores[m], docs, first, weighted)))
    save(DATA, "document_contrasts.csv", results)
    render_tables(documents, results)


if __name__ == "__main__":
    main()
