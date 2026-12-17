"""Reproduce matched thematic comparisons from stored v7 metrics. No inference or rescoring."""
from itertools import product, combinations
from collections import defaultdict
from pathlib import Path
import csv
import hashlib
import json
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MATRIX = HERE.parent / "thematic_matrix_r4_20261213"
MLX = HERE.parent / "thematic_e4b_mlx_reasoning_20261215/results"
OUT = ROOT / "outputs/sds_paired_20261215"
OUT.mkdir(exist_ok=True, parents=True)
MODELS = ["Carbon", "Sol", "31B", "Qwen4 API", "Qwen4 lokal", "E4B"]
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
    with (HERE / (name+".csv")).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def add(model, r):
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


for folder, label in [("sol-results","Sol"), ("gemma31b-results","31B"), ("carbon-results","Carbon"),
                      ("qwen4-results-660",None)]:
    for r in read(MATRIX / folder / "cases.csv"):
        add(label or {"local":"Qwen4 lokal","router":"Qwen4 API"}[r["side"]],r)
for r in read(HERE.parent/"thematic_manuscript_r4_20261213/cases.csv"):
    if r["model"]=="E4B" and (r["panel"]=="A" or (r["panel"]=="B" and r["strategy"]=="CoT")):
        add("E4B",r)
for mode in MODES:
    folder=ROOT/"real_runs/thematic-matrix-r4-20261213"/f"e4b-{mode.lower()}-cot"
    ev, = (folder/"evaluations").glob("*/fact_based_runs.csv")
    verified=json.loads((folder/"complete.json").read_bytes())
    sources[str((folder/"complete.json").relative_to(ROOT))]=digest(folder/"complete.json")
    fields={(r["doc_id"],r["section"]):r for r in read(ev.parent/"runs.csv")}
    for r in read(ev):
        assert r["fact_based_policy"].endswith("v7")
        doc, theme = r["doc_id"],r["section"]
        field=fields[doc,theme]
        path="real_runs/"+r["result_path"].split("real_runs/")[-1]
        raw=json.loads((ROOT/path).read_bytes())
        assert (doc, theme)==(raw["doc_id"],raw["section"]) and field["api_failure"]=="False"
        add("E4B",dict(mode=mode,strategy="CoT",doc=doc,theme=theme,source=path,sha=verified[path],
            valid=int(int(field["schema_errors"])==0),prompt=raw["prompt_sha1"],fact=float(r["fact_based_f1"])*100,
            content=float(field["f1"])*100,**{k:r["fact_based_"+k] for k in ("tp","fp","fn")}))

docs = sorted({r["doc"] for r in observations})
themes = sorted({r["theme"] for r in observations})
assert (len(matrix),len(docs),len(themes)) == (3960,10,11)
for doc, theme in product(docs,themes):
    group = [matrix[m,i,s,doc,theme] for m in MODELS for i,s in ARMS]
    assert len({r["tp"]+r["fn"] for r in group})==1,(doc,theme)
    assert len({r["fact"] is None for r in group})==1
    for s in PROMPTS:
        assert len({r["prompt"] for r in group if r["strategy"]==s})==1,(doc,theme,s)
assert len({r["sha"] for r in observations})==3960
for r in read(MLX/"cases.csv"):
    add("MLX "+r["effort"].title(),r)
assert len(matrix)==4400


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

for r in read(MATRIX/"gemma31b-results/summary.csv"):
    if r["mode"] in MODES and r["strategy"] not in PROMPTS: continue
    if r["mode"] not in MODES+["All"] or r["model"] not in MODELS: continue
    match=[s for s in summaries if s["scope"]=="11" and all(s[k]==r[k] for k in ("model","mode","strategy"))]
    if match:
        assert all(abs(match[0][k]-float(r[k]))<1e-8 for k in ("valid","fact","content","pooled"))
for r in read(MATRIX/"sol-results/contrasts.csv"):
    match,=[v for v in contrasts if v["kind"]=="Prompt" and v["scope"]=={"new4":"4","all11":"11"}[r["scope"]]
            and v["fixed"]=="Sol / "+r["mode"] and v["left"]+"-"+v["right"]==r["contrast"] and v["metric"]==r["metric"]]
    assert all(abs(match[k]-float(r[k]))<1e-8 for k in ("delta","low","high","n"))
for row in read(MATRIX/"qwen4-results-660/contrasts.csv"):
    if row["group"]=="All" or row["group"] in ("Text ZS","Text SS","Text CoT","Images ZS","Images SS","Images CoT"):
        fixed="All All" if row["group"]=="All" else row["group"]
        match,=[v for v in contrasts if v["scope"]=="11" and v["fixed"]==fixed and v["metric"]==row["metric"]
                and v["left"]=="Qwen4 API" and v["right"]=="Qwen4 lokal"]
        assert all(abs(match[k]+float(row[source]))<1e-8 for k,source in (("delta","delta"),("low","high"),("high","low")))
for row in read(MLX/"contrasts.csv"):
    if row["contrast"]=="None-Low" and row["group"] in ("Text","Images","All"):
        match,=[v for v in contrasts if v["kind"]=="MLX" and v["fixed"]==row["group"]+" ZS" and v["metric"]==row["metric"]]
        assert all(abs(match[k]+float(row[source]))<1e-8 for k,source in (("delta","delta"),("low","high"),("high","low")))
assert len([r for r in contrasts if r["kind"]=="Model" and r["scope"]=="11" and r["metric"]=="fact" and r["n"]==104])==90
assert all(len({matrix[m,i,s,d,t]["fact"] is None for m in MODELS for i,s in ARMS})==1 for d,t in product(docs,themes))
for name,data in dict(summary=summaries,contrasts=contrasts,by_doc=by_doc,by_theme=by_theme,
                      cases=observations,document_effects=documents,theme_effects=topics,largest_changes=highlights).items():
    save(name,data)
(HERE/"sources.json").write_text(json.dumps(sources,indent=2)+"\n")
with (HERE/"tables.json").open("w") as stream:
    json.dump(dict(summary=summaries,contrasts=contrasts,by_doc=by_doc,by_theme=by_theme,
                   docs=documents,topics=topics,highlights=highlights,models=MODELS,
                   mlx=read(MLX/"summary.csv")),stream,allow_nan=False)
print(len(observations),len(contrasts))
for s in summaries[:42]:
    print(s["model"],s["mode"],s["strategy"],round(s["fact"],3),s["valid"])
