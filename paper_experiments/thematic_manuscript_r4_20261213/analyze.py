"""Reproduce the thematic R4 tables offline using the archived score ledgers."""
import csv
import hashlib
import json
from itertools import product, combinations
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parent
SOURCES = {
    ('E4B','Text'): 'thematic_dynamic_single_shot_main_20261212',
    ('E4B','Images'): 'thematic_gemma_overnight_20261212/e4b-images',
    ('Sol','Text'): 'thematic_dynamic_single_shot_sol_batch_20261212',
    ('Sol','Images'): 'thematic_dynamic_single_shot_sol_images_20261212',
}
rows, files = {}, {}
def read(path, expected=None):
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if expected:
        assert sha == expected, path
    files[str(path.relative_to(ROOT))] = sha
    return raw.decode()

def save(name, data):
    with (HERE/name).open('w', newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)

def add(panel,model,mode,strategy,doc,theme,counts,content,valid,source,sha):
    raw=json.loads(read(ROOT/source,sha))
    assert (raw['doc_id'],raw['section'])==(doc,theme)
    assert raw['mode']=={'Text':'pymupdf','Images':'multimodal'}[mode]
    assert raw['strategy']=={'ZS':'zero-shot','SS':'few-shot','CoT':'zero-shot-cot'}[strategy]
    assert bool(valid)==(not raw['schema_errors'])
    tp,fp,fn=counts
    den=2*tp+fp+fn
    key=panel,model,mode,strategy,doc,theme
    assert key not in rows
    rows[key]=dict(panel=panel,model=model,mode=mode,strategy=strategy,doc=doc,theme=theme,
        tp=tp,fp=fp,fn=fn,fact=200*tp/den if den else None,content=content,valid=int(valid),
        tokens=raw['prompt_tokens'],output=raw['completion_tokens'],seconds=raw['latency_s'] or None,
        prompt=raw['prompt_sha1'],source=source,sha=sha)

for (model,mode),folder in SOURCES.items():
    data=json.loads(read(BASE/folder/'results.json'))
    cases=data['cases']
    if 'r2-r5-v7' in cases:
        cases=cases['r2-r5-v7']
    for key,pair in cases.items():
        for label,strategy in [('zero_shot','ZS'),('single_shot','SS')]:
            arm=pair[label]
            ev=data['evidence'][key][label]
            c=arm['content_counts']
            tp,fp,fn,wv,pc=[c.get(k,0) for k in ('TP','FP','FN','WV','PC')]
            d=2*tp+fp+fn+2*wv+pc
            add('A',model,mode,strategy,*key.split('/'),
                [arm['facts']['fact_based_'+k] for k in ('tp','fp','fn')],
                200*tp/d if d else None,arm['schema_valid'],ev['path'],ev['sha256'])

def import_row(panel,model,r):
    a=panel=='B'
    score=r['f1' if a else 'revised_f1']
    add(panel,model,'Text' if r['mode']=='pymupdf' else 'Images',
        'ZS' if r['strategy']=='zero-shot' else 'CoT',r['doc_id'],r['section'],
        [int(r['fact_'+k]) for k in ('tp','fp','fn')],100*float(score) if score else None,
        int(r['schema_errors' if a else 'original_schema_errors'])==0,
        r['source' if a else 'snapshot'],r['source_sha256' if a else 'sha256'])

for model in ['E4B','Carbon','Sol']:
    path=BASE/'thematic_r2_r5_scorer_v7_20261212'/model.lower()/'cases.csv'
    for r in csv.DictReader(read(path).splitlines()):
        import_row('B',model,r)
path=BASE/'thematic_r2_r1_20261211/rescoring/20261211T072556.323534Z/cases.csv'
for r in csv.DictReader(read(path).splitlines()):
    if r['arm'].startswith('Legacy_') and r['common_to_all']=='True':
        import_row('C',r['arm'][7:],r)

panels={p:[r for r in rows.values() if r['panel']==p] for p in 'ABC'}
assert [len(x) for x in panels.values()]==[880,840,632]
assert len({r['sha'] for r in rows.values()})==2072
docs=sorted({r['doc'] for r in rows.values()})
themes=sorted({r['theme'] for r in rows.values()})
assert len(docs)==10 and len(themes)==11
for doc,theme in product(docs,themes):
    group=[r for r in panels['A'] if (r['doc'],r['theme'])==(doc,theme)]
    assert len(group)==8 and len({r['tp']+r['fn'] for r in group})==1
    for s in ['ZS','SS']:
        assert len({r['prompt'] for r in group if r['strategy']==s})==1
for key,r in rows.items():
    if key[0]=='B' and key[1]!='Carbon' and key[3]=='ZS':
        assert rows['A',*key[1:]]['sha']==r['sha'] and rows['A',*key[1:]]['fact']==r['fact']
save('cases.csv',list(rows.values()))
(HERE/'sources.json').write_text(json.dumps(files,indent=2,sort_keys=True)+'\n')

def subset(g,**filters):
    return [r for r in g if all(r[k]==v for k,v in filters.items())]

def describe(g):
    tp,fp,fn=[sum(r[k] for r in g) for k in ('tp','fp','fn')]
    def mean(k):
        vals=[r[k] for r in g if r[k]!=None]
        return float(np.mean(vals)) if vals else None
    return dict(n=len(g),defined=sum(r['fact']!=None for r in g),content=mean('content'),fact=mean('fact'),
        precision=100*tp/(tp+fp) if tp+fp else None,recall=100*tp/(tp+fn) if tp+fn else None,
        pooled=200*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,valid=sum(r['valid'] for r in g),
        tokens=sum(r['tokens'] for r in g),output=sum(r['output'] for r in g),seconds=mean('seconds'),timed=sum(r['seconds'] is not None for r in g),
        tp=tp,fp=fp,fn=fn)

weights=np.random.default_rng(20261213).multinomial(10,[.1]*10,size=20000)
comparisons=[]
def contrast(panel,dim,base,target,group,label,metric='fact'):
    def keyed(value):
        return {tuple(r[k] for k in ['doc','theme','model','mode','strategy'] if k!=dim):r[metric]
            for r in group if r[dim]==value and r[metric]!=None}
    a,b=keyed(base),keyed(target)
    keys=sorted(a.keys() & b.keys())
    diffs=np.array([b[k]-a[k] for k in keys])*(100 if metric=='valid' else 1)
    ids=[docs.index(k[0]) for k in keys]
    sums=np.bincount(ids,diffs,minlength=10)
    counts=np.bincount(ids,minlength=10)
    assert min(counts)>0
    low,high=np.quantile((weights@sums)/(weights@counts),[.025,.975])
    comparisons.append(dict(panel=panel,group=label,contrast=target+'-'+base,metric=metric,n=len(keys),
        delta=np.mean(diffs),low=low,high=high,**dict(zip(docs,sums/counts))))

summaries=[]
for p,g in panels.items():
    models=sorted({r['model'] for r in g})
    other='SS' if p=='A' else 'CoT'
    for m in models:
        block=subset(g,model=m)
        summaries.append(dict(panel=p,model=m,mode='All',strategy='All',**describe(block)))
        for mode in ('Text','Images'):
            for s in ('ZS',other):
                summaries.append(dict(panel=p,model=m,mode=mode,strategy=s,**describe(subset(block,mode=mode,strategy=s))))
            for metric in ['fact','valid','content']:
                contrast(p,'strategy','ZS',other,subset(block,mode=mode),m+' '+mode,metric)
        for s in ['ZS',other]:
            contrast(p,'mode','Text','Images',subset(block,strategy=s),m+' '+s)
    for m,n in combinations(models,2):
        contrast(p,'model',m,n,g,'All')
        for mode,s in product(['Text','Images'],['ZS',other]):
            contrast(p,'model',m,n,subset(g,mode=mode,strategy=s),mode+' '+s)
save('summary.csv',summaries)
save('contrasts.csv',comparisons)
for dim in ['doc','theme']:
    result=[]
    for r in summaries:
        g=subset(panels[r['panel']],model=r['model'])
        if r['mode']!='All':
            g=subset(g,mode=r['mode'],strategy=r['strategy'])
        for value in sorted({x[dim] for x in g}):
            result.append({**{k:r[k] for k in ('panel','model','mode','strategy')},dim:value,
                **describe(subset(g,**{dim:value}))})
    save('by_'+dim+'.csv',result)

design=[]
for k in product(['E4B','31B','Carbon','Sol'],['Text','Images'],['ZS','SS','CoT'],docs,themes):
    r=rows.get(('A',*k)) or rows.get(('B',*k))
    design.append(dict(zip(['model','mode','strategy','doc','theme'],k),source=r['source'] if r else '',
        status='included' if r else 'outside snapshot'))
save('design.csv',design)
print(len(rows),len(design),sum(r['status']=='included' for r in design))

# Keep the tabular source tied directly to the score ledgers.
def table(name, data):
    text=''.join(' & '.join(f'{v:.2f}' if isinstance(v,float) else str(v) for v in row)+r' \\'+'\n' for row in data)
    (ROOT/'paper/data'/f'r4-{name}.tex').write_text(text)

table('primary',[(r['model'],r['mode'],r['strategy'],r['content'],r['fact'],r['precision'],r['recall'],r['pooled'],r['valid'])
    for r in summaries if r['panel']=='A' and r['mode']!='All'])
table('secondary',[(r['panel'],r['model'],r['defined'],r['content'],r['fact'],r['pooled'],r['valid'],r['n'])
    for r in summaries if r['panel']!='A' and r['mode']=='All'])
labels=['German storage class','Identifiers','Physicochemical properties','Safety-related properties',
        'Accidental release','Firefighting','First aid','GHS classification','GHS labelling','Handling and storage','Personal protection']
table('themes',[(label,*[describe(subset(panels['A'],theme=t,model=m))[k]
        for m in ['E4B','Sol'] for k in ['content','fact']]) for t,label in zip(themes,labels,strict=True)])
table('paired',[(r['group'],r['contrast'].replace('-', ' $-$ '),r['metric'].capitalize(),r['n'],
        *[f"${r[k]:+.2f}$" for k in ['delta','low','high']])
        for r in comparisons if r['panel']=='A' and r['metric']!='content'])
table('resources',[(r['model'],r['mode'],r['strategy'],f"{r['tokens']:,}",f"{r['output']:,}",
        r['seconds'] if r['timed']==r['n'] else '--') for r in summaries if r['panel']=='A' and r['mode']!='All'])

def demonstration_deltas(group):
    return next(r for r in comparisons if r['panel']=='A' and r['group']==group
                and r['contrast']=='SS-ZS' and r['metric']=='fact')

text=demonstration_deltas('E4B Text')
images=demonstration_deltas('E4B Images')
suppliers=['Roth','Linde','Hach','Roche','Phillips','Henkel','Akzo Nobel','Univar','Ricca','BASF']
lines=[]
for i,(doc,name) in enumerate(zip(docs,suppliers,strict=True)):
    assert name.lower().replace(' ','') in doc.lower()
    lines.append(r'\pairpoint{%d}{%s}{%.4f}{%.4f}'%(10-i,name,text[doc],images[doc]))
(ROOT/'paper/data/r4-points.tex').write_text('\n'.join(lines)+'\n')
