"""Reproduce Table S41 from the five R4-25 main configurations."""
import csv
from fractions import Fraction
from pathlib import Path

from theme_labels import THEME_NAMES

BASE = Path(__file__).resolve().parent
COMMERCIAL = ("Carbon", "Sol")
OPEN = ("31B", "Qwen4 lokal", "E4B")
MODES = ("Text", "Images")
PROMPTS = {"ZS": "ZS", "SS": "SS", "CoT": "ZS+CoT"}
FOUR = {"Identifiers", "World_GHS_Classification",
        "Physical_Chemical_Properties", "Safety_Related_Properties"}
DOCUMENTS = {
    "SDS_Acetone_DE-EN_Roth_T906": "Roth",
    "SDS_CarbonDioxide_EN_Linde": "Linde",
    "SDS_Chlorine_EN_Hach": "Hach",
    "SDS_Loctite406_DE_Henkel": "Henkel",
    "SDS_EthanolBio_EN_Roche": "Roche",
    "SDS_Gasoline_EN_Phillips": "Phillips",
    "SDS_Piryt_EN_AkzoNobel": "Akzo Nobel",
    "SDS_SULFURIC_EN_Univar": "Univar",
    "SDS_Sodium_EN_Ricca": "Ricca",
    "SDS_ecovio_PS1606_DE_BASF": "BASF",
}


def strata(keys):
    yield "Overall", "All conditions", keys
    for mode in MODES:
        yield "Input", mode, [k for k in keys if k[2] == mode]
    for code, label in PROMPTS.items():
        yield "Prompt", label, [k for k in keys if k[3] == code]
    for mode in MODES:
        for code, label in PROMPTS.items():
            yield "Condition", f"{mode}, {label}", [k for k in keys if k[2:] == (mode, code)]
    for theme in sorted(THEME_NAMES):
        yield "Theme", THEME_NAMES[theme], [k for k in keys if k[1] == theme]
    for doc, label in DOCUMENTS.items():
        yield "SDS", label, [k for k in keys if k[0] == doc]
    for label, themes in [("Seven themes", set(THEME_NAMES) - FOUR), ("Other four themes", FOUR)]:
        yield "Theme set", label, [k for k in keys if k[1] in themes and k[3] in ("ZS", "CoT")]


def main():
    cases = {m: {} for m in COMMERCIAL + OPEN}
    with (BASE / "evidence/cases.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            model = r["model"]
            if model not in cases:
                continue
            key = (r["doc"], r["theme"], r["mode"], r["strategy"])
            assert key not in cases[model]
            cases[model][key] = tuple(int(r[k]) for k in ("tp", "fp", "fn"))
    keys = [(d, t, i, p) for d in DOCUMENTS for t in THEME_NAMES for i in MODES for p in PROMPTS]
    assert len(keys) == 660 and all(set(rows) == set(keys) for rows in cases.values())
    for k in keys:
        assert len({rows[k][0] + rows[k][2] for rows in cases.values()}) == 1

    pools = [("Commercial", COMMERCIAL), ("all_open", OPEN)]
    pools.extend((m.split()[0], (m,)) for m in OPEN)
    ledger, lines = [], []
    previous = None
    for group, label, subset in strata(keys):
        if previous != group:
            if previous:
                lines.append(r"\midrule")
            previous = group
        scores = {}
        row = dict(group=group, label=label, responses_per_model=len(subset))
        for name, models in pools:
            counts = [sum(cases[m][k][j] for m in models for k in subset) for j in range(3)]
            tp, fp, fn = counts
            scores[name] = Fraction(200 * tp, 2 * tp + fp + fn)
            for field, value in zip(("tp", "fp", "fn"), counts):
                row[f"{name}_{field}"] = value
            row[f"{name}_f1"] = float(scores[name])
        commercial = scores.pop("Commercial")
        all_open = scores.pop("all_open")
        all_gap = commercial - all_open
        best = max(scores.values())
        winner = " / ".join(m for m in scores if scores[m] == best)
        gap = commercial - best
        row.update(best_open=winner, best_f1=float(best), gap_pp=float(gap), all_open_gap_pp=float(all_gap))
        ledger.append(row)
        display = rf"\emph{{{label}}}" if group == "Theme" else label
        delta = f"{float(gap):+.2f}" if gap else "0.00"
        all_delta = f"{float(all_gap):+.2f}" if all_gap else "0.00"
        lines.append(" & ".join((display, str(len(subset)), f"{float(commercial):.2f}",
                                 f"{float(all_open):.2f}", f"${all_delta}$",
                                 winner, f"{float(best):.2f}", f"${delta}$")) + r" \\")
    with (BASE / "evidence/pooled-comparisons.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ledger[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(ledger)
    (BASE / "data/pooled-comparisons.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
