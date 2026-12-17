"""Rebuild the R4-25 paired score ledgers from stored R2-r5/v8 results."""
from itertools import product, combinations
from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import json
import numpy as np
import os

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("SDS_PROJECT_ROOT", HERE.parents[1])).resolve()
MATRIX = ROOT / "paper_experiments/thematic_matrix_r4_20261213"
BASELINE = ROOT / "paper_experiments/thematic_paired_20261215"
MLX = ROOT / "paper_experiments/thematic_e4b_mlx_reasoning_20261215/results"
OUT = HERE / "evidence"
MODELS = ["Carbon", "Sol", "31B", "Qwen4 lokal", "E4B"]
MODES = ["Text", "Images"]
PROMPTS = ["ZS", "SS", "CoT"]
ARMS = list(product(MODES, PROMPTS))
FOUR = {"World_GHS_Classification","Physical_Chemical_Properties","Safety_Related_Properties","Identifiers"}
SEED = 20261213
WEIGHTS = np.random.default_rng(SEED).multinomial(10, [.1]*10, size=20000)
sources = {}
matrix = {}
observations = []
summaries, contrasts, documents, topics, highlights = [], [], [], [], []


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    sources[str(path.relative_to(ROOT))] = digest(path)
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def save(name, rows):
    with (OUT / (name+".csv")).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


replay = {r["sha"]: r for r in read(ROOT / "paper_experiments/thematic_r2_r5_scorer_v8_20261217/cases.csv")}

def add(model, r):
    verified = replay[r["sha"]]
    assert verified["model"] == model
    assert all(verified[k].lower() == r[k].lower() for k in ("doc","theme","mode","strategy"))
    assert all(verified["v7_"+k] == r[k] for k in ("tp","fp","fn"))
    assert verified["valid"] == r["valid"]
    r = dict(r, **{k: verified["v8_"+k] for k in ("fact","content","tp","fp","fn")})
    ident = (model, r["mode"], r["strategy"], r["doc"], r["theme"])
    assert ident not in matrix and digest(ROOT / r["source"]) == r["sha"], ident
    tp, fp, fn, valid = [int(r[k]) for k in ("tp","fp","fn","valid")]
    den = 2*tp+fp+fn
    f = 200*tp/den if den else None
    assert (not r["fact"] if f is None else abs(float(r["fact"]) - f) < 1e-8), ident
    content = float(r["content"]) if r["content"] != "" else None
    assert (f is None) == (content is None) and valid in (0,1)
    row = dict(model=model, mode=r["mode"], strategy=r["strategy"], doc=r["doc"], theme=r["theme"],
               fact=f, content=content, valid=valid, tp=tp, fp=fp, fn=fn, prompt=r["prompt"],
               source=r["source"], sha=r["sha"])
    matrix[ident] = row
    observations.append(row)


case_fields = ("mode", "strategy", "doc", "theme")
baseline = read(BASELINE / "cases.csv")
former_qwen = {tuple(r[k] for k in case_fields): r for r in baseline if r["model"] == "Qwen4 lokal"}
low_qwen = {
    tuple(r[k] for k in case_fields): r
    for r in read(MATRIX / "qwen4-reasoning-paired-20261216" / "cases.csv")
    if r["effort"] == "low"
}
assert former_qwen.keys() == low_qwen.keys() and len(low_qwen) == 660
for key, row in low_qwen.items():
    assert row["prompt"] == former_qwen[key]["prompt"], key
for row in baseline:
    if row["model"] in MODELS:
        key = tuple(row[k] for k in case_fields)
        add(row["model"], low_qwen[key] if row["model"] == "Qwen4 lokal" else row)

docs = sorted({r["doc"] for r in observations})
themes = sorted({r["theme"] for r in observations})
assert (len(matrix),len(docs),len(themes)) == (3300,10,11)
for doc, theme in product(docs,themes):
    group = [matrix[m,i,s,doc,theme] for m in MODELS for i,s in ARMS]
    assert len({r["tp"]+r["fn"] for r in group})==1,(doc,theme)
    assert len({r["fact"] is None for r in group})==1
    for s in PROMPTS:
        assert len({r["prompt"] for r in group if r["strategy"]==s})==1,(doc,theme,s)
assert len({r["sha"] for r in observations})==3300
for r in read(MLX/"cases.csv"):
    add("MLX "+r["effort"].title(),r)
assert len(matrix)==3740


def describe(rows):
    tp,fp,fn,valid = (sum(r[k] for r in rows) for k in ("tp","fp","fn","valid"))
    defined=[r for r in rows if r["fact"] is not None]
    return dict(n=len(rows), defined=len(defined), fact=np.mean([r["fact"] for r in defined]),
                content=np.mean([r["content"] for r in defined]), valid=valid, rate=100*valid/len(rows),
                pooled=200*tp/(2*tp+fp+fn),tp=tp,fp=fp,fn=fn)


def select(model, mode="All", strategy="All", scope="11"):
    return [r for (m,i,s,d,t),r in matrix.items() if m==model and mode in ("All",i) and strategy in ("All",s)
            and (scope=="11" or (t in FOUR)==(scope=="4"))]


def compare(kind, fixed, left, right, a, b, scope="11"):
    def keyed(rows):
        varying = [k for k in ("mode","strategy") if len({v[k] for v in rows}) > 1]
        result = {(r["doc"],r["theme"],*(r[k] for k in varying)):r for r in rows}
        assert len(result)==len(rows)
        return result
    x,y=keyed(a),keyed(b)
    assert x.keys()==y.keys()
    for metric in ("fact","content","valid"):
        keys=[k for k in sorted(x) if x[k][metric] is not None and y[k][metric] is not None]
        scale=100 if metric=="valid" else 1
        va,vb = (np.array([r[k][metric] for k in keys])*scale for r in (x,y))
        diff=va-vb
        ids=[docs.index(k[0]) for k in keys]
        counts=np.bincount(ids,minlength=10)
        sums=np.bincount(ids,weights=diff,minlength=10)
        assert min(counts)>0
        low,high=np.quantile((WEIGHTS@sums)/(WEIGHTS@counts),[.025,.975])
        loo=(sums.sum()-sums)/(counts.sum()-counts)
        tag=dict(scope=scope,kind=kind,fixed=fixed,left=left,right=right,metric=metric)
        stats=dict(**tag,n=len(keys),a=va.mean(),b=vb.mean(),delta=diff.mean(),low=low,high=high,
                   wins=int((diff>1e-9).sum()),ties=int((abs(diff)<=1e-9).sum()),losses=int((diff< -1e-9).sum()),
                   loo_min=loo.min(),loo_max=loo.max())
        assert stats["n"]==stats["wins"]+stats["ties"]+stats["losses"]
        assert abs(stats["a"]-stats["b"]-stats["delta"])<1e-9
        contrasts.append(stats)
        if scope=="11" and metric=="fact":
            for j,doc in enumerate(docs):
                documents.append(dict(**tag,doc=doc,n=int(counts[j]),delta=sums[j]/counts[j],without=loo[j]))
            if kind in ("Prompt","Input","Model") and len(keys)==104:
                for t in themes:
                    mask=np.array([k[1]==t for k in keys])
                    topics.append(dict(**tag,theme=t,n=int(mask.sum()),delta=diff[mask].mean()))
                j=int(np.argmax(abs(diff)))
                highlights.append(dict(**tag,doc=keys[j][0],theme=keys[j][1],a=va[j],b=vb[j],delta=diff[j]))


for scope in ("11","4","7"):
    for m in MODELS:
        for i,s in [("All","All"),*ARMS]:
            group=select(m,i,s,scope)
            stats=describe(group)
            assert stats["defined"]=={"11":104,"4":40,"7":64}[scope]*(6 if i=="All" else 1)
            summaries.append(dict(scope=scope,model=m,mode=i,strategy=s,**stats))
        for mode in MODES:
            for a,b in (("SS","ZS"),("CoT","ZS"),("CoT","SS")):
                compare("Prompt",m+" / "+mode,a,b,select(m,mode,a,scope),select(m,mode,b,scope),scope)
        for s in [*PROMPTS,"All"]:
            compare("Input",m+" / "+s,"Images","Text",select(m,"Images",s,scope),select(m,"Text",s,scope),scope)
        if scope=="11":
            for a,b in product(PROMPTS,PROMPTS):
                if a!=b:
                    compare("Both",m,"Images "+a,"Text "+b,select(m,"Images",a),select(m,"Text",b))
    for mode,s in [*ARMS,("All","All"),("Text","All"),("Images","All")]:
        for a,b in combinations(MODELS,2):
            compare("Model",mode+" "+s,a,b,select(a,mode,s,scope),select(b,mode,s,scope),scope)
def prompt_changes(model, mode, a, b):
    pairs=[]
    for doc,theme in product(docs,themes):
        x,y=(matrix[model,mode,s,doc,theme] for s in (a,b))
        pair=dict(x)
        for field in ("fact","content","valid"):
            pair[field]=None if x[field] is None else x[field]-y[field]
        pairs.append(pair)
    return pairs


for m in MODELS:
    for a,b in (("SS","ZS"),("CoT","ZS"),("CoT","SS")):
        compare("Interaction",m+" / "+a+"-"+b,"Text","Images",
                prompt_changes(m,"Text",a,b),prompt_changes(m,"Images",a,b))
compare("Panel A","ZS + SS","Sol","E4B",*[ [r for r in select(m) if r["strategy"]!="CoT"] for m in ("Sol","E4B") ])
for mode in ["All",*MODES]:
    compare("MLX",mode+" ZS","MLX Low","MLX None",select("MLX Low",mode),select("MLX None",mode))
by_doc,by_theme=[],[]
for m in MODELS:
    group=select(m)
    for field,names,dest in [("doc",docs,by_doc),("theme",themes,by_theme)]:
        for name in names:
            dest.append(dict(model=m,group=name,**describe([r for r in group if r[field]==name])))

for model in MODELS:
    group = [r for r in replay.values() if r["model"] == model]
    overall, = [s for s in summaries if s["scope"]=="11" and s["model"]==model and s["mode"]=="All"]
    assert len(group)==overall["n"]==660
    for metric in ("fact","content"):
        vals=[float(r["v8_"+metric]) for r in group if r["v8_"+metric]]
        assert len(vals)==624 and abs(overall[metric]-np.mean(vals))<1e-8
for r in read(MATRIX/"sol-results/contrasts.csv"):
    match,=[v for v in contrasts if v["kind"]=="Prompt" and v["scope"]=={"new4":"4","all11":"11"}[r["scope"]]
            and v["fixed"]=="Sol / "+r["mode"] and v["left"]+"-"+v["right"]==r["contrast"] and v["metric"]==r["metric"]]
    assert all(abs(match[k]-float(r[k]))<1e-8 for k in ("delta","low","high","n"))
for mode in ["Text","Images","All"]:
    for metric in ("fact","content","valid"):
        match,=[v for v in contrasts if v["kind"]=="MLX" and v["fixed"]==mode+" ZS" and v["metric"]==metric]
        a,b=[describe(select("MLX "+arm,mode)) for arm in ("Low","None")]
        field="rate" if metric=="valid" else metric
        assert abs(match["delta"]-(a[field]-b[field]))<1e-8
assert len([r for r in contrasts if r["kind"]=="Model" and r["scope"]=="11" and r["metric"]=="fact" and r["n"]==104])==60
assert all(len({matrix[m,i,s,d,t]["fact"] is None for m in MODELS for i,s in ARMS})==1 for d,t in product(docs,themes))
for name,data in dict(summary=summaries,contrasts=contrasts,by_doc=by_doc,by_theme=by_theme,
                      cases=observations,document_effects=documents,theme_effects=topics,largest_changes=highlights).items():
    save(name,data)
(OUT/"sources.json").write_text(json.dumps(sources,indent=2)+"\n")
print(f"Verified {len(observations)} archived observations and recomputed {len(contrasts)} contrasts.")
