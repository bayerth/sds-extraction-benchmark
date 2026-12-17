"""Reproduce the post hoc analyses in Supplement S17 from the archived main cases."""
import csv
from collections import Counter, defaultdict
from pathlib import Path

from build_pooled_comparisons import COMMERCIAL, OPEN, DOCUMENTS, MODES, PROMPTS
from theme_labels import THEME_NAMES, theme_label

BASE = Path(__file__).resolve().parent
PROPERTIES = ("Physical_Chemical_Properties", "Safety_Related_Properties")


def read_cases():
    with (BASE / "evidence/projected-em-cases.csv").open(newline="") as stream:
        exact = {r["sha256"]: r for r in csv.DictReader(stream)}
    assert len(exact) == 3300
    cases = {}
    with (BASE / "evidence/cases.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            model, mode, prompt = r["model"], r["mode"], r["strategy"]
            if model not in COMMERCIAL + OPEN:
                continue
            e = exact.pop(r["sha"])
            assert (e["model"], e["input"], e["prompt"]) == (model.split()[0], mode, PROMPTS[prompt])
            assert (e["doc"], e["theme"]) == (r["doc"], r["theme"])
            key = (model, mode, prompt, r["doc"], r["theme"])
            assert key not in cases
            tp, fp, fn = (int(r[c]) for c in ("tp", "fp", "fn"))
            assert bool(tp + fp + fn) == bool(int(e["defined_f1"]))
            cases[key] = (tp, fp, fn, int(e["exact"]))
    assert not exact
    assert set(cases) == {(m, i, p, d, t) for m in COMMERCIAL + OPEN for i in MODES
                          for p in PROMPTS for d in DOCUMENTS for t in THEME_NAMES}
    return cases


def scores(cases, models, themes, condition=None, omit=None):
    rows = (counts for (m, i, p, d, t), counts in cases.items()
            if m in models and t in themes and d != omit
            and (condition is None or (i, p) == condition))
    tp, fp, fn, _ = map(sum, zip(*rows))
    return (100 * tp / (tp + fp), 100 * tp / (tp + fn), 200 * tp / (2 * tp + fp + fn))


def precision_recall(cases):
    lines = []
    subsets = [("All eleven themes", THEME_NAMES), ("Both property themes", PROPERTIES)]
    subsets.extend((theme_label(t), [t]) for t in PROPERTIES)
    for label, themes in subsets:
        a = scores(cases, COMMERCIAL, themes)
        b = scores(cases, ["31B"], themes)
        lines.append(label + " & " + " & ".join(f"{n:.2f}" for n in a + b) + r" \\")
        if themes == THEME_NAMES:
            continue
        tests = [((i, p), None) for i in MODES for p in PROMPTS] + [(None, d) for d in DOCUMENTS]
        for condition, omit in tests:
            a = scores(cases, COMMERCIAL, themes, condition, omit)
            b = scores(cases, ["31B"], themes, condition, omit)
            assert a[0] < b[0] and a[1] > b[1] and a[2] < b[2]
    (BASE / "data/property-tradeoff.tex").write_text("\n".join(lines) + "\n")


def agreement(cases):
    targets = defaultdict(list)
    documents = Counter()
    carbon = Counter()
    for (m, i, p, d, t), (tp, fp, fn, em) in cases.items():
        targets[t, d].append((tp + fn, fp + fn))
        documents[m, i, p, d] += int(fp + fn > 0)
        if (m, i, p) == ("Carbon", "Images", "ZS"):
            carbon[em, bool(fp), bool(fn)] += 1
    assert len(documents) == 300 and min(documents.values()) == 2
    assert carbon == {(1, False, False): 53, (0, False, False): 18,
                      (0, True, False): 17, (0, False, True): 1, (0, True, True): 21}
    lines = []
    total = Counter()
    for t in THEME_NAMES:
        counts = Counter()
        for d in DOCUMENTS:
            rows = targets[t, d]
            assert len(rows) == 30 and len({n for n, _ in rows}) == 1
            if rows[0][0]:
                counts["populated"] += 1
                counts["matched" if min(errors for _, errors in rows) == 0 else "unmatched"] += 1
        total.update(counts)
        lines.append(theme_label(t) + " & {populated} & {matched} & {unmatched}".format_map(counts) + r" \\")
    assert total == {"populated": 104, "matched": 80, "unmatched": 24}
    lines.extend([r"\midrule", "Total & {populated} & {matched} & {unmatched}".format_map(total) + r" \\"])
    (BASE / "data/target-agreement.tex").write_text("\n".join(lines) + "\n")
    print("Carbon (EM, FP present, FN present)", carbon)
    print("Number of themes with discrepancies per SDS and configuration", sorted(Counter(documents.values()).items()))


if __name__ == "__main__":
    main_cases = read_cases()
    precision_recall(main_cases)
    agreement(main_cases)

