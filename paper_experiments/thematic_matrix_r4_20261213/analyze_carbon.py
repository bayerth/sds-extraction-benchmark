"""Offline R4 Carbon import, full-matrix scoring and paired comparison with Sol."""
from collections import Counter
import csv
from decimal import Decimal
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import analyze_sol as sol
import carbon_run as run

m = sol.m
REPORT = m.HERE / 'carbon-results'
MODES, METHODS = sol.MODES, sol.METHODS
SOL = sol.REPORT / 'cases.csv'
sha = m.runtime.sha


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def import_carbon(files):
    specs, parts = run.inventory()
    done, usd = run.progress(run.OUT, specs)
    assert done == set(specs) and not list(run.OUT.glob('*.pending')) and usd <= run.LIMIT
    paths = {arm:m.previous.paths(m.load(arm)) for arm in run.EXPECTED}
    ids, fresh = set(), []
    for cid,body in run.staged(specs,parts):
        r = specs[cid]
        receipt = run.OUT / (cid+'.json')
        files[m.relative(receipt)] = sha(receipt)
        rec = json.loads(receipt.read_bytes())
        assert rec['price_cap']==run.PRICE and rec['custom_id']==cid
        ans=rec['response']
        assert ans['id'] not in ids
        ids.add(ans['id'])
        choice,=ans['choices']
        usage=ans['usage']
        reason=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens',0)
        reply=(choice['message'].get('content') or '',usage['prompt_tokens'],usage['completion_tokens'],reason,rec['seconds'])
        cfg=m.load(r['arm'])
        pdf=Path(cfg['sds_dir'])/(r['doc']+'.pdf')
        assert sha(pdf)==r['pdf_sha256']
        ex=m.extractor(cfg)
        req=ex.prepare_section_request(pdf,r['theme'])
        assert req['system_message']==body['messages'][0]['content']
        user=body['messages'][1]['content']
        assert req['user_message']==(user if isinstance(user,str) else user[0]['text'])
        assert req['input_chars']==int(r['input_chars'])
        ex.client=SimpleNamespace(model=run.MODEL,protocol='openai',clear_history=lambda:None,
            send_pdf_request=lambda *args,**kwargs: reply,
            runtime_info=dict(request_id=ans['id'],model_returned=ans['model'],route=ans.get('provider'),
                              reasoning_effort='low',max_completion_tokens=32768,started=rec['started']))
        with patch.object(m.workflow,'send_text',return_value=reply):
            result=ex.extract_section(pdf,r['theme'])
        result.timestamp=rec['started']
        result.finish_reason=choice.get('finish_reason')
        result.raw_api_response=ans
        result.response_source='content'
        result.refusal=choice['message'].get('refusal')
        assert result.prompt_sha1==r['prompt_sha1']
        path=paths[r['arm']].get((r['doc'],r['theme']))
        if path is None:
            path=m.workflow.save_result(result,Path(cfg['extraction_dir'])/'google--gemini-4-carbon')
        raw=json.loads(path.read_bytes())
        assert raw['raw_api_response']==ans and raw['data']==result.data
        assert raw['prompt_sha1']==r['prompt_sha1'] and raw['schema_errors']==result.schema_errors
        fresh.append(dict(r,source=m.relative(path),sha=sha(path),usd=run.cost(rec),
                          receipt=m.relative(receipt),seconds=rec['seconds'],request_id=ans['id']))
    assert len(fresh)==380 and sum(r['usd'] for r in fresh)==usd
    return fresh


def key(r):
    return tuple(r[k] for k in ('mode','strategy','doc','theme'))


def select(rows,**filters):
    return [r for r in rows if all(r[k]==v for k,v in filters.items())]


def describe(group):
    s=sol.describe(group)
    tp,fp,fn=(s[k] for k in ('tp','fp','fn'))
    s['precision']=100*tp/(tp+fp) if tp+fp else None
    s['recall']=100*tp/(tp+fn) if tp+fn else None
    return s


def paired(a,b,axis,label,contrast,docs,weights,metric):
    def keyed(rows):
        return {tuple(r[k] for k in ('doc','theme','mode','strategy') if k!=axis):r[metric]
                for r in rows if r[metric] is not None}
    left,right=keyed(a),keyed(b)
    keys=sorted(left.keys() & right.keys())
    diffs=np.array([right[k]-left[k] for k in keys])*(100 if metric=='valid' else 1)
    ids=[docs.index(k[0]) for k in keys]
    count=np.bincount(ids,minlength=10)
    sums=np.bincount(ids,diffs,minlength=10)
    assert count.min()>0
    low,high=np.quantile((weights@sums)/(weights@count),[.025,.975])
    loo=(diffs.sum()-sums)/(len(keys)-count)
    return dict(group=label,contrast=contrast,metric=metric,n=len(keys),delta=diffs.mean(),
                low=low,high=high,wins=(diffs>1e-10).sum(),ties=(abs(diffs)<=1e-10).sum(),
                losses=(diffs< -1e-10).sum(),loo_min=loo.min(),loo_max=loo.max(),
                **dict(zip(docs,sums/count)))


def main():
    REPORT.mkdir(exist_ok=True)
    files={}
    m.runtime.verify()
    fresh=import_carbon(files)
    old=[r for r in read(m.BASE/'cases.csv') if r['model']=='Carbon' and r['panel']=='B']
    assert len(old)==280
    rows=[]
    with patch.object(sol.batch,'MODEL',run.MODEL):
        for r in old+fresh:
            value=sol.score(r)
            if 'panel' in r:
                for k in ('fact','content'):
                    assert (value[k] is None and not r[k]) or abs(value[k]-float(r[k]))<1e-8
            rows.append(dict(value,origin='new' if 'usd' in r else 'archived',
                        **{k:r.get(k,'') for k in ('usd','seconds','receipt','request_id')}))
    rows.sort(key=key)
    other=read(SOL)
    docs=sorted({r['doc'] for r in rows})
    themes=sorted({r['theme'] for r in rows})
    assert len(docs)==10 and len(themes)==11
    for model in (rows,other):
        assert len(model)==660 and set(map(key,model))==set(product(MODES,METHODS,docs,themes))
    for r in other:
        assert sha(m.ROOT/r['source'])==r['sha']
        for k in ('tp','fp','fn','valid','prompt_tokens','completion_tokens','reasoning_tokens'):
            r[k]=int(r[k])
        for k in ('fact','content'):
            r[k]=float(r[k]) if r[k] else None
    for r,s in zip(rows,sorted(other,key=key),strict=True):
        assert key(r)==key(s) and r['prompt']==s['prompt'] and r['tp']+r['fn']==s['tp']+s['fn']
    weights=np.random.default_rng(20261213).multinomial(10,[.1]*10,size=20000)
    pairs=[]
    def compare(a,b,axis,label,contrast):
        for metric in ('fact','content','valid'):
            pairs.append(paired(a,b,axis,label,contrast,docs,weights,metric))
    compare(other,rows,None,'all','Carbon-Sol')
    for mode in MODES:
        for a,b in [('ZS','SS'),('ZS','CoT'),('SS','CoT')]:
            compare(select(rows,mode=mode,strategy=a),select(rows,mode=mode,strategy=b),
                    'strategy',mode,b+'-'+a)
        for method in METHODS:
            cond=dict(mode=mode,strategy=method)
            compare(select(other,**cond),select(rows,**cond),None,mode+' '+method,'Carbon-Sol')
    for method in METHODS:
        compare(select(rows,mode='Text',strategy=method),select(rows,mode='Images',strategy=method),
                'mode',method,'Images-Text')
    sol.save('contrasts.csv',pairs)
    sol.save('cases.csv',rows)
    summary=[]
    for name,g in [('Carbon',rows),('Sol',other)]:
        for scope,group in [('all11',g),('original4',[r for r in g if r['theme'] in m.runtime.contract.FOUR]),
                            ('other7',[r for r in g if r['theme'] in m.runtime.contract.SEVEN])]:
            for mode,method in [('All','All'),*product(MODES,METHODS)]:
                block=group if mode=='All' else select(group,mode=mode,strategy=method)
                summary.append(dict(model=name,scope=scope,mode=mode,strategy=method,**describe(block)))
    sol.save('summary.csv',summary)
    for dim,labels in [('doc',docs),('theme',themes)]:
        table=[]
        for value in labels:
            for mode,method in [('All','All'),*product(MODES,METHODS)]:
                cond={dim:value}
                if mode!='All':
                    cond.update(mode=mode,strategy=method)
                a,b=select(rows,**cond),select(other,**cond)
                ca,so=describe(a),describe(b)
                diff=ca['fact']-so['fact'] if ca['fact'] is not None and so['fact'] is not None else None
                table.append(dict(**{dim:value},mode=mode,strategy=method,**ca,sol_fact=so['fact'],
                                  sol_content=so['content'],delta=diff))
        sol.save('by_'+dim+'.csv',table)
    costs=[]
    new=select(rows,origin='new')
    for mode,method in [('All','All'),*product(MODES,METHODS)]:
        group=new if mode=='All' else select(new,mode=mode,strategy=method)
        usd=sum(r['usd'] for r in group)
        costs.append(dict(mode=mode,strategy=method,usd=usd,eur=usd/run.RATE,
            seconds=sum(r['seconds'] for r in group),**describe(group)))
    sol.save('new380.csv',costs)
    files.update({r['source']:r['sha'] for r in rows})
    for path in [Path(__file__),Path(run.__file__),Path(sol.__file__),SOL,m.HERE/'matrix.py',
                 m.HERE/'manifest.json',run.STAGE/'index.json',m.HERE/'requests.csv',m.BASE/'cases.csv',
                 *REPORT.glob('*.csv'),*m.HERE.glob('carbon-*.yaml')]:
        files[m.relative(path)]=sha(path)
    for doc,theme in product(docs,themes):
        path=Path('ground_truth_thematic_r2-r5')/doc.removeprefix('SDS_')/(theme+'.json')
        files[str(path)]=sha(path)
    for path in Path('schemas_thematic_r2-r2').glob('*.json'):
        files[str(path)]=sha(path)
    sol.batch.write_json(REPORT/'sources.json',files)
    sol.archive(files)
    print('Archived scores reproduced, full 660-cell coverage verified, no external calls.')


if __name__=='__main__':
    with patch('socket.socket.connect',side_effect=RuntimeError('Offline only')), \
            patch.object(m.workflow,'build_prompt',m.prompt),patch.object(sol,'REPORT',REPORT):
        main()
