"""Screen R4-25 scores by the position of each theme's main source section."""
import csv
import hashlib
import re
from collections import Counter
from pathlib import Path
from statistics import mean

import pymupdf

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
SCORES = ROOT / "paper/r4-25/evidence/cases.csv"
MANIFEST = ROOT / "data/sds_paper_v2/manifest.csv"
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


def positions(row):
    path = ROOT / row["source_file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row["source_sha256"]
    with pymupdf.open(path) as pdf:
        pages = [page.get_text("text", sort=False) for page in pdf]
        assert len(pages) == int(row["pages"])
        offsets = {}
        for n in range(1, 11):
            page_id = int(row[f"s{n:02}_page"]) - 1
            pattern = rf"(?m)^[ \t]*(?:(?:SECTION|Section|ABSCHNITT)\s+)?{n}[.:]\s+[A-Za-z].*$"
            heading = re.search(pattern, pages[page_id])
            assert heading, (path, n)
            char = sum(map(len, pages[:page_id])) + heading.start()
            page = pdf[page_id]
            rect = page.search_for(heading.group().strip()[:18])[0]
            offsets[n] = (char / sum(map(len, pages)), (page_id + rect.y0 / page.rect.height) / len(pdf))
        # Phillips text extraction orders section headings 4 and 3 differently.
        # End each interval at the next heading in the respective representation.
        result = {}
        for section in set(SECTIONS.values()):
            for idx, mode in enumerate(("Text", "Images")):
                start = offsets[section][idx]
                end = min(v[idx] for v in offsets.values() if v[idx] > start)
                result[section, mode] = (start, (start + end) / 2, end)
        return result


def summarize(rows):
    return dict(n=len(rows), low=sum(x["fact"] < 50 for x in rows),
                low_pct=100 * mean(x["fact"] < 50 for x in rows),
                below70_pct=100 * mean(x["fact"] < 70 for x in rows),
                mean_f1=mean(x["fact"] for x in rows),
                mean_recall=mean(100*x["tp"]/(x["tp"]+x["fn"]) for x in rows))


def adjusted(rows, key, omit=""):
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
                assert len({(r["model"], r["strategy"]) for r in cell}) == len(cell) == 15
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
    sources = {Path(r["source_file"]).stem: r for r in read(MANIFEST)
               if Path(r["source_file"]).stem in docs}
    assert len(sources) == 10
    anchors = {d: positions(r) for d, r in sources.items()}
    screen = []
    for r in defined:
        if r["theme"] == "DE_TRGS_510_Storage_class":
            continue
        s = SECTIONS[r["theme"]]
        start, midpoint, end = anchors[r["doc"]][s, r["mode"]]
        screen.append(dict(doc=r["doc"], model=r["model"], mode=r["mode"], strategy=r["strategy"],
                           theme=r["theme"], section=s, start=start, midpoint=midpoint, end=end,
                           fact=float(r["fact"]), tp=int(r["tp"]), fp=int(r["fp"]), fn=int(r["fn"])))
    assert len(screen) == 3000
    assert set(Counter((r["doc"],r["theme"],r["mode"]) for r in screen).values()) == {15}
    save("cases.csv", screen)
    stats = []
    for key in ["midpoint", "start"]:
        for group in ["all", "Text", "Images", "excluding_9", *SECTIONS]:
            subset = [r for r in screen if group in ("all", r["mode"], r["theme"])
                      or (group == "excluding_9" and r["section"] != 9)]
            for level in range(3):
                part = [r for r in subset if int(r[key]*3) == level]
                if part:
                    stats.append(dict(anchor=key, group=group, third=level+1, **summarize(part)))
    save("groups.csv",stats)
    save("adjusted.csv", [adjusted(screen, key, omit) for key in ("midpoint", "start")
                          for omit in ["", *sorted(docs)]])
    save("documents.csv", [dict(doc=d, **summarize([r for r in screen if r["doc"] == d]))
                           for d in sorted(docs)])
    print("Max midpoint", max(r["midpoint"] for r in screen))
    print("Low by theme",Counter(r["theme"] for r in screen if r["fact"] < 50))


if __name__ == "__main__":
    main()
