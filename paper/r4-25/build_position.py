"""Screen R4-25 scores by the position of each theme's main source section."""
from theme_labels import theme_label
import csv
from collections import Counter
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parent
OUT = BASE / "evidence"
SCORES = OUT / "cases.csv"
SECTIONS = {
    "Identifiers": 1,
    "World_GHS_Classification": 2,
    "World_GHS_Labeling": 2,
    "World_First_Aid_Measures": 4,
    "World_Firefighting_Measures": 5,
    "World_Accidental_Release_Measures": 6,
    "World_Handling_and_Storage": 7,
    "World_Personal_Protection_Measures": 8,
    "Physical_Chemical_Properties": 9,
    "Safety_Related_Properties": 9,
}


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(name, records):
    with (OUT / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def summarize(rows):
    return dict(n=len(rows), low=sum(x["fact"] < 50 for x in rows),
                low_pct=100 * mean(x["fact"] < 50 for x in rows),
                below70_pct=100 * mean(x["fact"] < 70 for x in rows),
                mean_f1=mean(x["fact"] for x in rows),
                mean_recall=mean(100*x["tp"]/(x["tp"]+x["fn"]) for x in rows))


def adjusted(rows, key, omit="", responses_per_cell=15):
    """Descriptive slope after removing SDS and theme means in each balanced mode."""
    import numpy as np

    sample = [r for r in rows if r["doc"] != omit]
    docs = sorted({r["doc"] for r in sample})
    blocks = []
    for mode in ("Text", "Images"):
        cells = []
        for doc in docs:
            for theme in SECTIONS:
                cell = [r for r in sample if r["doc"] == doc and r["theme"] == theme and r["mode"] == mode]
                assert len({(r["model"], r["strategy"]) for r in cell}) == len(cell) == responses_per_cell
                assert len({r[key] for r in cell}) == 1
                metrics = summarize(cell)
                cells.append([int(cell[0][key]*3),metrics["low_pct"],metrics["mean_f1"],metrics["mean_recall"]])
        a = np.array(cells).reshape(len(docs),len(SECTIONS),4)
        assert a[:,:,0].max() == 1
        x = a - a.mean(axis=0,keepdims=True) - a.mean(axis=1,keepdims=True) + a.mean(axis=(0,1))
        blocks.append(x.reshape(-1,4))
    data = np.vstack(blocks)
    slopes = (data[:,0] @ data[:,1:]) / (data[:,0] @ data[:,0])
    return dict(anchor=key, omitted=omit, low_pp=slopes[0], fact_pp=slopes[1], recall_pp=slopes[2])


def main():
    rows = [r for r in read(SCORES) if r["model"] in ("Sol", "31B", "Carbon", "Qwen4 lokal", "E4B")]
    assert len(rows) == len({r["sha"] for r in rows}) == 3300
    defined = [r for r in rows if r["fact"]]
    assert len(defined) == 3120
    print("All defined", len(defined), sum(float(r["fact"]) < 50 for r in defined))
    docs = {r["doc"] for r in rows}
    anchors = {}
    for row in read(OUT / "position_anchors.csv"):
        key = (row["doc"], int(row["section"]), row["mode"])
        start, end = float(row["start"]), float(row["end"])
        assert key not in anchors and 0 <= start < end <= 1
        anchors[key] = (start, (start + end) / 2, end)
    assert len(anchors) == 160
    screen = []
    for r in defined:
        if r["theme"] == "DE_TRGS_510_Storage_class":
            continue
        s = SECTIONS[r["theme"]]
        start, midpoint, end = anchors[r["doc"], s, r["mode"]]
        screen.append(dict(doc=r["doc"], model=r["model"], mode=r["mode"], strategy=r["strategy"],
                           theme=r["theme"], section=s, start=start, midpoint=midpoint, end=end,
                           fact=float(r["fact"]), tp=int(r["tp"]), fp=int(r["fp"]), fn=int(r["fn"])))
    assert len(screen) == 3000
    assert set(Counter((r["doc"],r["theme"],r["mode"]) for r in screen).values()) == {15}
    stats = []
    for key in ["midpoint", "start"]:
        for group in ["all", "Text", "Images", "excluding_9", *SECTIONS]:
            subset = [r for r in screen if group in ("all", r["mode"], r["theme"])
                      or (group == "excluding_9" and r["section"] != 9)]
            for level in range(3):
                part = [r for r in subset if int(r[key]*3) == level]
                if part:
                    stats.append(dict(anchor=key, group=group, third=level+1, **summarize(part)))
    slopes = [adjusted(screen, key, omit) for key in ("midpoint", "start")
              for omit in ["", *sorted(docs)]]
    save("position_groups.csv", stats)
    save("position_adjusted.csv", slopes)
    print("Maximum midpoint", max(r["midpoint"] for r in screen))
    write_screen_tables(stats, slopes)
    write_pilot_table()
    write_model_tables(screen, slopes)
    from position_conditions import build
    build(screen, OUT, read, save, summarize, table)


def table(stem, rows):
    lines = [" & ".join(row) + r" \\" for row in rows]
    (BASE / "data" / f"position-{stem}.tex").write_text("\n".join(lines) + "\n")


def write_screen_tables(stats, slopes):
    lookup = {(s["anchor"], s["group"], s["third"]): s for s in stats}
    rows = []
    for group, label in [("all", "All"), ("Text", "Text"), ("Images", "Images"),
                         ("excluding_9", "Without Section 9"), ("all", "Section start")]:
        anchor = "start" if label == "Section start" else "midpoint"
        for third in (1, 2):
            s = lookup[anchor, group, third]
            values = [f"{s[k]:.2f}" for k in ("low_pct", "below70_pct", "mean_f1", "mean_recall")]
            rows.append([label if third == 1 else "", "First" if third == 1 else "Middle",
                         f"{s['n']:,}", str(s["low"]), *values])
    table("groups", rows)

    rows = []
    for theme, section in SECTIONS.items():
        row = [str(section), theme_label(theme)]
        for third in (1, 2):
            s = lookup.get(("midpoint", theme, third))
            row.extend([str(s["n"]), str(s["low"]), f"{s['mean_f1']:.2f}"] if s else ["0", "--", "--"])
        rows.append(row)
    table("themes", rows)

    rows = []
    for key, label in [("midpoint", "Midpoint"), ("start", "Start")]:
        first, middle = (lookup[key, "all", third] for third in (1, 2))
        full, *loo = [s for s in slopes if s["anchor"] == key]
        assert not full["omitted"] and len(loo) == 10
        for outcome, field, metric in [("Mean fact F1", "mean_f1", "fact_pp"),
                                       ("Mean fact recall", "mean_recall", "recall_pp"),
                                       (r"Share below 50\%", "low_pct", "low_pp")]:
            estimates = [s[metric] for s in loo]
            values = [middle[field] - first[field], full[metric], min(estimates), max(estimates)]
            rows.append([label, outcome, *(f"${v:+.2f}$" for v in values)])
            label = ""
    table("adjusted", rows)


def write_model_tables(screen, pooled):
    """Repeat the design separately for the three prompts of each model."""
    models = ["Carbon", "Sol", "31B", "Qwen4 lokal", "E4B"]
    keys = [(r["doc"], r["theme"], r["mode"], r["strategy"]) for r in screen]
    assert len(set(keys)) == 600
    assert Counter(zip(keys, (r["model"] for r in screen))) == Counter(
        (key, model) for key in set(keys) for model in models)
    docs = sorted({r["doc"] for r in screen})
    metrics = ["fact_pp", "recall_pp", "low_pp"]
    groups, estimates = [], []
    raw, contrasts, ranges = [], [], []

    def signed(value):
        return f"${value:+.2f}$"

    for model in models:
        sample = [r for r in screen if r["model"] == model]
        label = "Qwen4" if model == "Qwen4 lokal" else model
        contrast_row = [label]
        for anchor in ("midpoint", "start"):
            for group in ["all", "excluding_9", "Text", "Images", *docs]:
                subset = [r for r in sample if group in ("all", r["mode"], r["doc"])
                          or (group == "excluding_9" and r["section"] != 9)]
                for third in (1, 2):
                    part = [r for r in subset if 1 + int(3 * r[anchor]) == third]
                    scores = summarize(part) if part else dict(n=0, low=0)
                    groups.append(dict(model=model, anchor=anchor, group=group, third=third, **scores))
                if group == "all" and anchor == "midpoint":
                    first, middle = groups[-2:]
                    assert (first["n"], middle["n"]) == (471, 129)
                    row = [label]
                    for stat in (first, middle):
                        row += [str(stat["low"]), f"{stat['low_pct']:.2f}", f"{stat['mean_f1']:.2f}"]
                    raw.append(row + [signed(middle["low_pct"] - first["low_pct"]),
                                      signed(middle["mean_f1"] - first["mean_f1"])])
            full, *omissions = [adjusted(sample, anchor, omit, responses_per_cell=3)
                                for omit in ["", *docs]]
            estimates.extend(dict(model=model, **r) for r in [full, *omissions])
            contrast_row.extend(signed(full[k]) for k in metrics)
            if anchor == "midpoint":
                limits = [label]
                for k in metrics:
                    values = [r[k] for r in omissions]
                    limits.extend([signed(min(values)), signed(max(values))])
                ranges.append(limits)
        contrasts.append(contrast_row)

    for ref in pooled:
        fits = [r for r in estimates if (r["anchor"], r["omitted"]) == (ref["anchor"], ref["omitted"])]
        assert len(fits) == 5
        for metric in metrics:
            assert abs(mean(r[metric] for r in fits) - ref[metric]) < 1e-10
    save("position_model_groups.csv", groups)
    save("position_model_adjusted.csv", estimates)
    table("models", raw)
    table("model-contrasts", contrasts)
    table("model-ranges", ranges)


def write_pilot_table():
    records = read(OUT / "position_pilot.csv")
    order = ("beginning", "middle", "end")
    labels = {"11": "Toxicology", "12": "Ecology", "15": "Regulatory information",
              "16": "Other information"}
    rows = []
    for parser, expected in [("recovered", 11), ("original", 8)]:
        triplets = []
        for number, name in labels.items():
            section = []
            for rep in range(3):
                selected = [r for r in records if r["parser"] == parser
                            and r["section"].startswith(number + "_") and int(r["repetition"]) == rep]
                by_position = {r["position"]: r for r in selected}
                assert len(selected) == 3 and set(by_position) == set(order)
                if any(r["eligible"] != "True" for r in selected):
                    continue
                assert len({r["prompt_tokens"] for r in selected}) == 1
                a, b, c = [100 * float(by_position[p]["fact_f1"]) for p in order]
                section.append([a, b, c, b - (a + c) / 2])
            triplets.extend(section)
            if parser == "recovered":
                rows.append(pilot_row(number + " " + name, section))
        assert len(triplets) == expected
        rows.append(pilot_row("After recovery" if parser == "recovered" else "Original parsing", triplets))
    table("pilot", rows)


def pilot_row(label, triplets):
    a, b, c, difference = map(mean, zip(*triplets))
    return [label, str(len(triplets)), f"{a:.2f}", f"{b:.2f}", f"{c:.2f}", f"${difference:.2f}$"]


if __name__ == "__main__":
    main()
