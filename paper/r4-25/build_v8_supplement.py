"""Recompute R4-25 ancillary comparisons and matched scorer sensitivity."""

from pathlib import Path
import csv, os
from statistics import mean, median
from hashlib import sha256
import json
import numpy as np

base = Path(__file__).resolve().parent
os.chdir(base)
root = Path(os.environ.get("SDS_PROJECT_ROOT", base.parents[1]))


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def tex(name, lines):
    Path("data/" + name + ".tex").write_text("\n".join(lines) + "\n")


def line(*cells):
    return " & ".join(map(str, cells)) + r" \\"


def fmt(x):
    return f"{x:.2f}"


def ci(r):
    return f"${r['delta']:+.2f}\\,[{r['lo']:.2f},{r['hi']:.2f}]$"


ledger = "paper_experiments/thematic_r2_r5_scorer_v8_20261217/cases.csv"
assert (
    sha256((root / ledger).read_bytes()).hexdigest()
    == json.loads(Path("evidence/sources.json").read_text())[ledger]
)
allrows = read(root / ledger)
main = ["Carbon", "Sol", "31B", "Qwen4 lokal", "E4B"]
extra = ["MLX None", "MLX Low", "Qwen4 None", "Qwen4 API"]
cases = [r for r in allrows if r["model"] in main + extra]
assert len(cases) == 5060
write("evidence/scorer-pairs.csv", cases)
docs = sorted({r["doc"] for r in cases})
weights = np.random.default_rng(20261213).multinomial(10, [0.1] * 10, size=20000)


def subset(model, mode="", strategy="", skip=False):
    return [
        r
        for r in cases
        if r["model"] == model
        and mode in ("", r["mode"])
        and strategy in ("", r["strategy"])
        and not (
            skip and "Linde" in r["doc"] and r["theme"] == "World_GHS_Classification"
        )
    ]


def vals(rows, k="v8_fact"):
    return {
        (r["doc"], r["theme"], r["mode"], r["strategy"]): float(r[k])
        * (100 if k in ("v7_exact", "v8_exact", "valid") else 1)
        for r in rows
        if r[k] != ""
    }


def diff(a, b):
    keys = sorted(a)
    assert a.keys() == b.keys()
    return {k: a[k] - b[k] for k in keys}


results = []


def compare(name, a, b):
    d = diff(a, b)
    sums = np.array([sum(v for k, v in d.items() if k[0] == doc) for doc in docs])
    n = np.array([sum(k[0] == doc for k in d) for doc in docs])
    lo, hi = np.quantile((weights @ sums) / (weights @ n), [0.025, 0.975])
    r = dict(
        name=name,
        n=len(d),
        a=mean(a.values()),
        b=mean(b.values()),
        delta=mean(d.values()),
        lo=lo,
        hi=hi,
        wins=sum(v > 1e-9 for v in d.values()),
        ties=sum(abs(v) <= 1e-9 for v in d.values()),
        losses=sum(v < -1e-9 for v in d.values()),
    )
    results.append(r)
    return r


def pooled(rows):
    t, p, n = [sum(int(r["v8_" + k]) for r in rows) for k in ("tp", "fp", "fn")]
    return 200 * t / (2 * t + p + n)


def valid(rows):
    return sum(int(r["valid"]) for r in rows)


def label(m):
    return m.replace(" lokal", "")


sensitivity = []
for m in main:
    rows = subset(m)
    f = compare(m + " v8-v7", vals(rows), vals(rows, "v7_fact"))
    c = compare(
        m + " content v8-v7", vals(rows, "v8_content"), vals(rows, "v7_content")
    )
    em = compare(m + " EM v8-v7", vals(rows, "v8_exact"), vals(rows, "v7_exact"))
    sensitivity.append(
        line(
            label(m),
            fmt(f["b"]),
            fmt(f["a"]),
            ci(f),
            f["wins"],
            fmt(c["b"]),
            fmt(c["a"]),
            fmt(em["b"]),
            fmt(em["a"]),
        )
    )
tex("sensitivity", sensitivity)
for version in ["v7", "v8"]:
    compare(
        "Qwen4 Low-None " + version,
        vals(subset("Qwen4 lokal"), version + "_fact"),
        vals(subset("Qwen4 None"), version + "_fact"),
    )
    for mode in ["", "images"]:
        compare(
            "31B-Qwen4 " + version + " " + (mode or "all"),
            vals(subset("31B", mode), version + "_fact"),
            vals(subset("Qwen4 lokal", mode), version + "_fact"),
        )
paired = []
for r in read("evidence/contrasts.csv"):
    if r["scope"] != "11":
        continue
    k, f, a, b = r["kind"], r["fixed"], r["left"], r["right"]
    if (
        k == "Prompt"
        and f.split(" / ")[0] in ("E4B", "Sol")
        and (a, b) == ("SS", "ZS")
        and r["metric"] != "content"
    ):
        tag = f.replace(" / ", " ")
    elif (
        k == "Input"
        and f in ("E4B / ZS", "E4B / SS", "Sol / ZS", "Sol / SS")
        and r["metric"] == "fact"
    ):
        tag = f.replace(" / ", " ")
    elif (
        k == "Model"
        and f in ("Text ZS", "Text SS", "Images ZS", "Images SS")
        and (a, b) == ("Sol", "E4B")
        and r["metric"] == "fact"
    ):
        tag = f
    elif k == "Panel A" and r["metric"] == "fact":
        tag = "All"
    else:
        continue
    paired.append(
        (
            tag,
            f"{a} $-$ {b}",
            r["metric"].title(),
            r["n"],
            *[f"${float(r[t]):+.2f}$" for t in ("delta", "low", "high")],
        )
    )
order = [
    "E4B Text",
    "E4B Images",
    "E4B ZS",
    "E4B SS",
    "Sol Text",
    "Sol Images",
    "Sol ZS",
    "Sol SS",
    "All",
    "Text ZS",
    "Text SS",
    "Images ZS",
    "Images SS",
]
assert len(paired) == 17
tex("r4-paired", [line(*r) for r in sorted(paired, key=lambda r: order.index(r[0]))])
points = []
for j, (doc, name) in enumerate(
    zip(
        docs,
        [
            "Roth",
            "Linde",
            "Hach",
            "Roche",
            "Phillips",
            "Henkel",
            "Akzo Nobel",
            "Univar",
            "Ricca",
            "BASF",
        ],
        strict=True,
    )
):

    def value(mode, st):
        return mean(v for k, v in vals(subset("E4B", mode, st)).items() if k[0] == doc)

    points.append(
        r"\pairpoint"
        + f"{{{10-j}}}{{{name}}}"
        + "".join(
            "{%.4f}" % (value(mode, "ss") - value(mode, "zs"))
            for mode in ("text", "images")
        )
    )
tex("r4-points", points)

primary = []
for row in read("evidence/summary.csv"):
    if (
        row["scope"] == "11"
        and row["model"] in ("E4B", "Sol")
        and row["mode"] in ("Text", "Images")
        and row["strategy"] in ("ZS", "SS")
    ):
        t, p, n = [int(row[k]) for k in ("tp", "fp", "fn")]
        primary.append(
            line(
                row["model"],
                row["mode"],
                row["strategy"],
                fmt(float(row["content"])),
                fmt(float(row["fact"])),
                fmt(100 * t / (t + p)),
                fmt(100 * t / (t + n)),
                fmt(float(row["pooled"])),
                row["valid"],
            )
        )
assert len(primary) == 8
tex("r4-primary", sorted(primary, key=lambda s: (s[:3], "Images" in s, "SS" in s)))
names = [
    "German storage class",
    "Identifiers",
    "Physicochemical properties",
    "Safety-related properties",
    "Accidental release",
    "Firefighting",
    "First aid",
    "GHS classification",
    "GHS labelling",
    "Handling and storage",
    "Personal protection",
]
themes = []
for name, theme in zip(names, sorted({r["theme"] for r in cases}), strict=True):
    scores = []
    for m in ["E4B", "Sol"]:
        rows = [
            r
            for r in subset(m)
            if r["theme"] == theme and r["strategy"] in ("zs", "ss")
        ]
        assert len(rows) == 40
        scores.extend(
            fmt(mean(vals(rows, k).values())) for k in ("v8_content", "v8_fact")
        )
    themes.append(line(name, *scores))
tex("r4-themes", themes)
secondary = []
seven = {
    "World_First_Aid_Measures",
    "World_Firefighting_Measures",
    "World_Accidental_Release_Measures",
    "World_Handling_and_Storage",
    "World_Personal_Protection_Measures",
    "World_GHS_Labeling",
    "DE_TRGS_510_Storage_class",
}
for m in ["Carbon", "E4B", "Sol"]:
    rows = [r for r in subset(m) if r["theme"] in seven and r["strategy"] != "ss"]
    assert len(rows) == 280
    secondary.append(
        line(
            "B",
            m,
            256,
            fmt(mean(vals(rows, "v8_content").values())),
            fmt(mean(vals(rows).values())),
            fmt(pooled(rows)),
            valid(rows),
            len(rows),
        )
    )
tex(
    "r4-secondary",
    secondary
    + [
        s
        for s in Path("data/r4-secondary.tex").read_text().splitlines()
        if s.startswith("C &")
    ],
)
deployment = []
reason = []
mlx = []
runtime = {}
for path in [
    "thematic_e4b_mlx_reasoning_20261215/results",
    "thematic_matrix_r4_20261213/qwen4-reasoning-paired-20261216",
]:
    for r in read(root / "paper_experiments" / path / "cases.csv"):
        runtime[r["sha"]] = float(r["seconds"])


def latency(rows):
    return fmt(median(runtime[r["sha"]] for r in rows))


for mode in ("text", "images", ""):
    for st in ("zs", "ss", "cot", "") if mode else ("",):
        tag = (
            (
                mode.title()
                + " "
                + {"zs": "ZS", "ss": "SS", "cot": "ZS+CoT", "": ", all prompts"}[st]
            ).replace(" ,", ",")
            if mode
            else "All conditions"
        )
        none, api, low = [
            subset(m, mode, st) for m in ["Qwen4 None", "Qwen4 API", "Qwen4 lokal"]
        ]
        r = compare("API-None " + tag, vals(api), vals(none))
        deployment.append(
            line(tag, r["n"], fmt(r["b"]), fmt(r["a"]), ci(r), valid(none), valid(api))
        )
        f = compare("Low-None " + tag, vals(low), vals(none))
        if not st:
            compare("Validity API-None " + tag, vals(api, "valid"), vals(none, "valid"))
            compare("Validity Low-None " + tag, vals(low, "valid"), vals(none, "valid"))
            print(tag, "Qwen4 medians", latency(none), latency(low))
            e = compare("EM " + tag, vals(low, "v8_exact"), vals(none, "v8_exact"))
            counts = [sum(int(r["v8_exact"]) for r in g) for g in (none, low)]
            reason.append(
                line(
                    mode.title() or "Both",
                    f"${f['b']:.2f}\\to{f['a']:.2f}$",
                    ci(f),
                    f"${counts[0]}/{len(low)}\\to{counts[1]}/{len(low)}$",
                    ci(e),
                )
            )
            for g in (none, low):
                print(
                    "populated EM",
                    mode,
                    g[0]["model"],
                    sum(int(r["v8_exact"]) for r in g if r["v8_fact"]),
                )
    if mode:
        for effort in ("None", "Low"):
            rows = subset("MLX " + effort, mode)
            med = latency(rows)
            mlx.append(
                line(
                    mode.title(),
                    effort,
                    fmt(mean(vals(rows, "v8_content").values())),
                    fmt(mean(vals(rows).values())),
                    fmt(pooled(rows)),
                    str(valid(rows)) + "/110",
                    med,
                )
            )
        compare(
            "Validity MLX " + mode,
            vals(subset("MLX Low", mode), "valid"),
            vals(subset("MLX None", mode), "valid"),
        )
        for skip in [False, True] if mode == "images" else [False]:
            compare(
                "MLX " + mode + str(skip),
                *[
                    vals(subset("MLX " + eff, mode, skip=skip))
                    for eff in ("Low", "None")
                ],
            )
tex(
    "deployment",
    [*deployment[:3], *deployment[4:7], r"\midrule", deployment[3], *deployment[7:]],
)
tex("reasoning", reason)
tex("mlx", mlx)
compare("API content", vals(api, "v8_content"), vals(none, "v8_content"))
for m in ["Qwen4 None", "Qwen4 API"]:
    gains = []
    for mode in ["text", "images"]:
        ss, zs = [
            {k[:2]: v for k, v in vals(subset(m, mode, s)).items()}
            for s in ["ss", "zs"]
        ]
        gains.append(diff(ss, zs))
        compare(m + " SS " + mode, ss, zs)
    compare(m + " interaction", *gains)
    compare("31B vs " + m, vals(subset("31B")), vals(subset(m)))
write("evidence/ancillary.csv", results)

# Tables S3 and S4 share the same estimates as the five-model comparison.
conditions = []
for row in read("evidence/summary.csv"):
    if (
        row["scope"] == "11"
        and row["model"] == "31B"
        and row["mode"] != "All"
        and row["strategy"] != "All"
    ):
        conditions.append(
            line(
                row["mode"],
                row["strategy"].replace("CoT", "ZS+CoT"),
                *[fmt(float(row[k])) for k in ("content", "fact", "pooled")],
                f"{row['valid']}/{row['n']}",
            )
        )
contrasts = []
for row in read("evidence/contrasts.csv"):
    if (
        row["scope"] != "11"
        or row["metric"] != "fact"
        or row["kind"] not in ("Prompt", "Input")
        or not row["fixed"].startswith("31B / ")
    ):
        continue
    group = row["fixed"].split(" / ")[1]
    if group == "All":
        continue
    name = (
        (row["left"] + " minus " + row["right"])
        .replace("Text", "text")
        .replace("CoT", "ZS+CoT")
    )
    contrasts.append(
        line(
            group.replace("CoT", "ZS+CoT"),
            name,
            f"${float(row['delta']):+.2f}$",
            f"$[{float(row['low']):.2f},\\,{float(row['high']):.2f}]$",
        )
    )
assert len(conditions) == 6 and len(contrasts) == 9
tex("gemma-conditions", conditions)
tex("gemma-contrasts", contrasts)
