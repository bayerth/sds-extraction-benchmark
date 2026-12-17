"""Generate Panel E rows from the frozen R2-r5/v7 paired analysis."""
import csv
from itertools import combinations, product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "paper" / "data"
MODELS = ["Carbon", "Sol", "31B", "Qwen4 lokal", "E4B"]
MODES = ["Text", "Images"]
PROMPTS = ["ZS", "SS", "CoT"]
CHANGES = [("SS", "ZS"), ("CoT", "ZS"), ("CoT", "SS")]


def read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def name(model):
    return model.replace(" lokal", "")


def row(*values):
    return " & ".join(values) + r" \\"


def save(table, lines):
    (OUT / f"r4-five-{table}.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


cases = [r for r in read(HERE / "cases.csv") if r["model"] in MODELS]
keys = {(r["model"], r["mode"], r["strategy"], r["doc"], r["theme"]) for r in cases}
assert len(cases) == len(keys) == 3300
hashes = {r["sha"] for r in cases}
previous = read(HERE.parent / "thematic_manuscript_r4_20261213" / "cases.csv")
ab = {r["sha"] for r in previous if r["panel"] in ("A", "B")}
d = {r["sha"] for r in read(HERE.parent / "thematic_matrix_r4_20261213" / "gemma31b-results" / "cases.csv")}
assert len(ab | d) == 2100 and (ab | d) <= hashes
assert not hashes.intersection(r["sha"] for r in previous if r["panel"] == "C")
stats = {(r["model"], r["mode"], r["strategy"]): r
         for r in read(HERE / "summary.csv") if r["scope"] == "11"}
effects = {(r["kind"], r["fixed"], r["left"], r["right"]): r
           for r in read(HERE / "contrasts.csv") if r["scope"] == "11" and r["metric"] == "fact"}
used = set()


def estimate(kind, fixed, left, right, count=104):
    key = kind, fixed, left, right
    r = effects[key]
    assert int(r["n"]) == count and key not in used
    used.add(key)
    diff, lo, hi = (float(r[k]) for k in ("delta", "low", "high"))
    font = r"\mathbf" if lo > 0 or hi < 0 else ""
    return "$" + rf"{font}{{{diff:+.2f}}}\,[{lo:.2f},{hi:.2f}]$"


def block(title):
    return rf"\midrule\multicolumn{{4}}{{@{{}}l}}{{\textit{{{title}}}}}\\"


means, totals = [], []
for m in MODELS:
    s = stats[m, "All", "All"]
    assert s["defined"] == "624" and s["n"] == "660"
    means.append(row(name(m), *(f'{float(stats[m, i, p]["fact"]):.2f}'
                                for i, p in product(MODES, PROMPTS))))
    totals.append(row(name(m), *(f"{float(s[k]):.2f}" for k in ("fact", "content", "pooled")), s["valid"]))
save("means", means)
save("totals", totals)

between = []
for title, fixed, count in [
    ("All prompts", ["All All", "Text All", "Images All"], [624, 312, 312]),
    ("Text", ["Text " + p for p in PROMPTS], [104]*3),
    ("Images", ["Images " + p for p in PROMPTS], [104]*3),
]:
    if title == "Text":
        between.append(r"\midrule Pair & ZS & SS & ZS+CoT \\")
    between.append(block(title))
    for a, b in combinations(MODELS, 2):
        between.append(row(name(a) + "$-$" + name(b),
                           *(estimate("Model", f, a, b, n) for f, n in zip(fixed, count))))
save("between", between)

within = []
for mode in MODES:
    within.append(block(mode))
    for m in MODELS:
        within.append(row(name(m), *(estimate("Prompt", f"{m} / {mode}", a, b) for a, b in CHANGES)))
within.append(block("Prompt change on text minus the same change on images"))
for m in MODELS:
    within.append(row(name(m), *(estimate("Interaction", f"{m} / {a}-{b}", "Text", "Images")
                                 for a, b in CHANGES)))
within.append(r"\midrule System & ZS & SS & ZS+CoT \\")
within.append(block("Images minus text at the same prompt"))
for m in MODELS:
    within.append(row(name(m), *(estimate("Input", f"{m} / {p}", "Images", "Text") for p in PROMPTS)))
save("within", within)

mixed = []
for offset in (1, 2):
    pairs = [(p, PROMPTS[(i+offset) % 3]) for i, p in enumerate(PROMPTS)]
    labels = [a + "$-$" + b for a, b in pairs]
    mixed.append(row("System", *labels))
    mixed.append(r"\midrule")
    for m in MODELS:
        mixed.append(row(name(m), *(estimate("Both", m, "Images " + a, "Text " + b) for a, b in pairs)))
    if offset == 1:
        mixed.append(r"\midrule")
save("mixed", mixed)
assert len(used) == 180


def prompt_summary():
    """Keep all five systems and both inputs together in each document draw."""
    scores = {(r["model"], r["mode"], r["strategy"], r["doc"], r["theme"]): float(r["fact"])
              for r in cases if r["fact"]}
    targets = sorted({key[-2:] for key in scores})
    docs = sorted({doc for doc, _ in targets})
    assert len(targets) == 104 and len(docs) == 10 and len(scores) == 3120
    doc_ids = [docs.index(doc) for doc, _ in targets]
    weights = np.random.default_rng(20261213).multinomial(10, [0.1] * 10, size=20000)
    denominator = weights @ np.bincount(doc_ids)

    def changes(model, mode, strategy):
        return np.array([scores[model, mode, strategy, *target] - scores[model, mode, "ZS", *target]
                         for target in targets])

    def effect(label, contrast, values):
        totals = np.bincount(doc_ids, weights=values)
        low, high = np.quantile((weights @ totals) / denominator, [0.025, 0.975])
        return row(label, contrast, f"${values.mean():+.2f}$", rf"$[{low:.2f},\,{high:.2f}]$")

    lines = []
    for label, inputs in [("Both modes", MODES), ("Text", ["Text"]), ("Images", ["Images"])]:
        for strategy, display in [("SS", "SS"), ("CoT", "ZS+CoT")]:
            values = [changes(m, i, strategy) for m, i in product(MODELS, inputs)]
            lines.append(effect(label, display + " minus ZS", np.mean(values, axis=0)))
    lines.append(r"\midrule")
    lines.append(effect("SS minus ZS, text", "Qwen4 minus Carbon",
                        changes("Qwen4 lokal", "Text", "SS") - changes("Carbon", "Text", "SS")))
    lines.append(effect("ZS+CoT minus ZS, Sol", "Text minus images",
                        changes("Sol", "Text", "CoT") - changes("Sol", "Images", "CoT")))
    save("prompt-effects", lines)


def modality_summary():
    """Compare image and text scores within each target, system and prompt."""
    records = {(r["model"], r["mode"], r["strategy"], r["doc"], r["theme"]): r for r in cases}
    targets = sorted({key[-2:] for key in records})
    docs = sorted({doc for doc, _ in targets})
    weights = np.random.default_rng(20261213).multinomial(10, [0.1] * 10, size=20000)
    lines, ledger = [], []
    for metric in ("fact", "content", "valid"):
        scale = 100 if metric == "valid" else 1
        values = np.array([[[[scale * float(records[m, mode, p, *t][metric] or "nan")
                              for t in targets] for p in PROMPTS] for m in MODELS] for mode in MODES])
        defined = np.isfinite(values[0, 0, 0])
        assert (np.isfinite(values) == defined).all()
        assert defined.sum() == (110 if metric == "valid" else 104)
        values = values[..., defined]
        ids = np.array([docs.index(t[0]) for t, keep in zip(targets, defined) if keep])
        counts = np.bincount(ids)
        denominator = weights @ counts

        def record(kind, label, difference, means=None):
            sums = np.bincount(ids, weights=difference)
            lo, hi = np.quantile((weights @ sums) / denominator, [0.025, 0.975])
            delta = difference.mean()
            text, images = means if means is not None else ("", "")
            ledger.append(dict(metric=metric, kind=kind, comparison=label, targets=len(ids),
                               text=text, images=images, delta=delta, low=lo, high=hi,
                               **dict(zip(docs, sums / counts))))
            if means is not None and (metric == "fact" or kind == "overall"):
                if label in ("ZS", "Carbon") or metric == "content":
                    lines.append(r"\midrule")
                lines.append(row(label, f"{text:.2f}", f"{images:.2f}", "$" + f"{delta:+.2f}$",
                                 rf"$[{lo:.2f},\,{hi:.2f}]$"))

        def summarize(kind, label, scores):
            diffs = (scores[1] - scores[0]).reshape(-1, len(ids)).mean(axis=0)
            record(kind, label, diffs, scores.reshape(2, -1).mean(axis=1))
            return diffs

        overall = {"fact": "All systems and prompts", "content": "Content F1", "valid": "Schema validity"}
        summarize("overall", overall[metric], values)
        prompts = {p: summarize("prompt", "ZS+CoT" if p == "CoT" else p, values[:, :, j])
                   for j, p in enumerate(PROMPTS)}
        systems = {m: summarize("system", name(m), values[:, j]) for j, m in enumerate(MODELS)}
        if metric == "fact":
            for kind, group in (("system interaction", systems), ("prompt interaction", prompts)):
                for a, b in combinations(group, 2):
                    record(kind, f"{name(a)} minus {name(b)}", group[a] - group[b])
    assert len(ledger) == 40
    with (HERE / "modality.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ledger[0]))
        writer.writeheader()
        writer.writerows(ledger)
    save("modality", lines)


def adjusted_comparisons():
    """Adjust each of the three sets of ten system comparisons separately."""
    scores = {(r["model"], r["mode"], r["strategy"], r["doc"], r["theme"]): float(r["fact"])
              for r in cases if r["fact"]}
    targets = sorted({key[-2:] for key in scores})
    assert len(scores) == 3120 and len(targets) == 104
    text_gains = {m: np.array([scores[m, "Text", "SS", *t] - scores[m, "Text", "ZS", *t]
                               for t in targets]) for m in MODELS}
    image_gains = {m: np.mean([[scores[m, "Images", p, *t] - scores[m, "Text", p, *t]
                                for t in targets] for p in PROMPTS], axis=0) for m in MODELS}
    cot_gains = {m: np.mean([[scores[m, mode, "CoT", *t] - scores[m, mode, "ZS", *t]
                              for t in targets] for mode in MODES], axis=0) for m in MODELS}
    # Preserve the signs in the original text SS and modality tables.
    pairs = list(combinations(MODELS, 2))
    simultaneous_intervals(targets, text_gains, [(b, a) for a, b in pairs], "text_ss_pairs")
    simultaneous_intervals(targets, cot_gains, pairs, "cot_pairs")
    result = simultaneous_intervals(targets, image_gains, pairs, "modality_pairs")
    original = {r["comparison"]: r for r in read(HERE / "modality.csv")
                if r["kind"] == "system interaction" and r["metric"] == "fact"}
    for r in result:
        old = original[r["first"] + " minus " + r["second"]]
        for key, source in [("delta", "delta"), ("point_low", "low"), ("point_high", "high")]:
            assert abs(r[key] - float(old[source])) < 1e-10


def simultaneous_intervals(targets, gains, pairs, filename):
    """Use the bootstrap maximum absolute standardized deviation within a family."""
    docs = sorted({doc for doc, _ in targets})
    assert len(docs) == 10 and len(pairs) == 10
    ids = np.array([docs.index(doc) for doc, _ in targets])
    weights = np.random.default_rng(20261213).multinomial(10, [0.1] * 10, size=20000)
    counts = np.bincount(ids)
    totals = np.column_stack([np.bincount(ids, weights=gains[a] - gains[b]) for a, b in pairs])
    observed = totals.sum(axis=0) / counts.sum()
    draws = (weights @ totals) / (weights @ counts)[:, None]
    lower, upper = np.quantile(draws, [0.025, 0.975], axis=0)
    se = draws.std(axis=0, ddof=1)
    assert np.all(se > 0) and draws.shape == (20000, 10)
    # One fixed scale per contrast. Keep document multiplicities synchronized.
    maxima = np.max(np.abs(draws - observed) / se, axis=1)
    critical = np.quantile(maxima, 0.95)
    lines, ledger = [], []
    for j, (a, b) in enumerate(pairs):
        delta = observed[j]
        lo, hi = delta - critical * se[j], delta + critical * se[j]
        exceedances = int(np.count_nonzero(maxima >= abs(delta) / se[j]))
        p = (exceedances + 1) / (len(maxima) + 1)
        assert np.isclose(delta, gains[a].mean() - gains[b].mean())
        assert (lo > 0 or hi < 0) == (p < 0.05)
        ledger.append(dict(first=name(a), second=name(b), targets=len(targets),
                           first_gain=gains[a].mean(), second_gain=gains[b].mean(), delta=delta,
                           point_low=lower[j], point_high=upper[j], bootstrap_se=se[j],
                           critical=critical, simultaneous_low=lo, simultaneous_high=hi,
                           exceedances=exceedances, adjusted_p=p,
                           **dict(zip(docs, totals[:, j] / counts))))
        estimate_text = f"{delta:+.2f}"
        if lo > 0 or hi < 0:
            estimate_text = r"\mathbf{" + estimate_text + "}"
        lines.append(row(name(a) + "$-$" + name(b), "$" + estimate_text + "$",
                         "$[" + f"{lower[j]:.2f}," + r"\," + f"{upper[j]:.2f}]$",
                         "$[" + f"{lo:.2f}," + r"\," + f"{hi:.2f}]$", f"{p:.4f}"))
    with (HERE / f"{filename}.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ledger[0]))
        writer.writeheader()
        writer.writerows(ledger)
    save(filename.replace("_", "-"), lines)
    return ledger


prompt_summary()
modality_summary()
adjusted_comparisons()
print("Panel E verified: 3300 cells, 180 contrasts, 8 prompt summaries, 40 modality estimates and three adjusted families of 10 pairs.")
