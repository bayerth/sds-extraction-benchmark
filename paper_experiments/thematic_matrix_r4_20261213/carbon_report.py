"""Write paper evidence from the verified offline Carbon comparison."""
import csv
from collections import Counter
import json
from pathlib import Path
from statistics import mean

import analyze_carbon as analysis

report=analysis.REPORT
read=analysis.read
select=analysis.select
rows=read(report/'cases.csv')
totals=select(read(report/'summary.csv'),scope='all11')
contrasts=select(read(report/'contrasts.csv'),metric='fact')
costs=read(report/'new380.csv')


def record(items, **filters):
    row,=select(items,**filters)
    return row


def number(row,key):
    return float(row[key])


def fmt(row,key):
    return f"{number(row,key):.2f}"


def passages(row):
    output=json.loads(Path(row['source']).read_bytes())['data'][row['theme']]
    result=Counter()
    for field,items in output.items():
        for item in items:
            text=item['Text']
            for part in text if isinstance(text,list) else [text]:
                result[field,part]+=1
    return result


def handling():
    audit=[]
    for a in select(rows,theme='World_Handling_and_Storage',strategy='ZS'):
        b=record(rows,theme=a['theme'],strategy='SS',mode=a['mode'],doc=a['doc'])
        audit.append(dict(doc=a['doc'],mode=a['mode'],zs=a['fact'],ss=b['fact'],
                          delta=number(b,'fact')-number(a,'fact'),identical_field_text=passages(a)==passages(b),
                          zs_source=a['source'],ss_source=b['source']))
    analysis.sol.REPORT=report
    analysis.sol.save('handling.csv',audit)
    losses=[r for r in audit if r['delta']<0]
    assert len(losses)==12 and sum(r['identical_field_text'] for r in losses)==7
    return audit


def render():
    audit=handling()
    top=costs[0]
    lines=['# Carbon results for the eleven-theme R4 matrix','',
        '14 December 2026. Gemini 4 Carbon via OpenRouter. All 380 new requests completed with HTTP 200, distinct response IDs and normal stop. All parsed and passed schema validation. Of these, 371 responses used Markdown fences and nine returned plain JSON. No repairs were needed.',
        '', '## New run and cost','',
        f"The 380 new responses cost USD {top['usd']} (EUR {fmt(top,'eur')} at the fixed 1.0820 rate). The inference budget was EUR 38. The summed request time was {float(top['seconds'])/60:.1f} minutes. Charges exclude the 280 earlier controls. [Run details](new380.csv).",'',
        '| Input | Prompt | Calls | Input tokens | Output tokens | USD | EUR |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for r in costs:
        lines.append(f"| {r['mode']} | {r['strategy']} | {r['n']} | {int(r['prompt_tokens']):,} | {int(r['completion_tokens']):,} | {fmt(r,'usd')} | {fmt(r,'eur')} |")
    lines+=['','## Matched evaluation','',
        'The new run added all 220 single-shot (SS) requests and the 160 zero-shot (ZS) and stepwise checking (CoT) requests on the four original themes. The 280 archived requests cover the other seven themes under ZS and CoT. Scoring those outputs again reproduced their original v7 counts, content and fact F1 and validity. The 380 new responses alone have a different theme mix by prompt and should not be used to compare prompt strategies.',
        '', 'Ten SDSs, eleven themes, full PyMuPDF text or all 150 dpi pages, one generation per condition, Low reasoning, 32,768 output limit. Generation uses R2-r2 and evaluation uses R2-r5 references with scorer v7. All 660 cases have matching prompt fingerprints and reference fact counts across Carbon and Sol. Each condition includes six correctly empty German storage-class cases with undefined F1, leaving 104 defined pairs. Schema validity includes all 110. Mean F1 weights each defined case equally. Pooled scores combine fact counts. All scores are percentages.',
        '', '| Input | Prompt | Valid | Mean content | Mean fact | Pooled P | Pooled R | Pooled F1 | Sol mean fact | Carbon minus Sol (pp) |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for a in select(totals,model='Carbon'):
        b=record(totals,model='Sol',mode=a['mode'],strategy=a['strategy'])
        lines.append(f"| {a['mode']} | {a['strategy']} | {a['valid']}/{a['n']} | "+' | '.join(fmt(a,k) for k in ('content','fact','precision','recall','pooled'))+f" | {fmt(b,'fact')} | {number(a,'fact')-number(b,'fact'):+.2f} |")
    lines+=['','## Paired fact F1 contrasts','',
        'Pointwise 95% percentile intervals use 20,000 paired resamples of the ten documents with replacement (NumPy seed 20261213). Each draw keeps the observations of each SDS together. The final columns give the minimum and maximum after dropping one SDS. Repeated conditions increase the number of cases but leave the independent sample at ten documents.',
        '', '| Fixed | Contrast | Pairs | Mean pp | 95% interval | Wins/ties/losses | Leave-one-out range |',
        '| --- | --- | ---: | ---: | --- | --- | --- |']
    for r in contrasts:
        lines.append(f"| {r['group']} | {r['contrast']} | {r['n']} | {fmt(r,'delta')} | [{fmt(r,'low')}, {fmt(r,'high')}] | {r['wins']}/{r['ties']}/{r['losses']} | {fmt(r,'loo_min')} to {fmt(r,'loo_max')} |")
    for dim in ('doc','theme'):
        lines+=['','## '+('Documents' if dim=='doc' else 'Themes'),'',
           '| '+dim.title()+' | Defined | Carbon content | Carbon fact | Sol fact | Difference (pp) | Carbon FP | Carbon FN |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for r in select(read(report/('by_'+dim+'.csv')),mode='All'):
            lines.append(f"| {r[dim]} | {r['defined']} | {fmt(r,'content')} | {fmt(r,'fact')} | {fmt(r,'sol_fact')} | {fmt(r,'delta')} | {r['fp']} | {r['fn']} |")
    lines+=['','## Interpretation and checks','',
        'The highest observed mean fact F1 was 90.85% with image ZS. CoT added little on average. For image CoT, a single Phillips safety-properties request contributed 17,369 of 21,166 reported reasoning tokens in the new run. The lower text SS mean relative to ZS warrants a closer look at how the evaluator treats context.','']
    for mode in ('Text','Images'):
        h=select(audit,mode=mode)
        lines.append(f"- {mode}. Handling and storage contributed {sum(r['delta'] for r in h)/104:+.2f} points to SS minus ZS across 104 defined pairs. Its own mean difference was {mean(r['delta'] for r in h):+.2f} points across ten documents.")
    lines+=['',
        'Across both input modes, 12 of 20 handling and storage scores declined. In seven of the twelve, the multiset of exact (field, Text item) pairs, including multiplicity, was identical. This diagnostic ignores headings and other scope metadata. It cannot establish that the outputs have equivalent meaning. On Ricca the SS answers preserved the entire passage under the same field but omitted the source heading that established the context. In both modes this changed four matches to four surplus and four missed facts. The reported scores remain unchanged. [Paired records](handling.csv).',
        '', 'Physicochemical properties accounted for 954 of the 1,740 surplus fact units. These include representation and scope mismatches. They cannot be interpreted as a count of invented claims.',
        '', 'The intervals are exploratory, with no adjustment for multiple comparisons or generation variability. Serving dates and hosted routes differ. The scoring rules were refined on the study documents. There is no independent double annotation. The manuscript snapshot remains unchanged.',
        '', '## Reproduction','',
        'From the repository root run the following offline commands. The first script verifies the staged inputs, imports archived answers through the project parser, scores all Carbon cases and checks the Sol case ledger. The second writes the diagnostic and this report.',
        '', '```sh', '.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/analyze_carbon.py', '.venv/bin/python paper_experiments/thematic_matrix_r4_20261213/carbon_report.py','```','',
        '[Cases](cases.csv) · [Conditions and subsets](summary.csv) · [All contrasts](contrasts.csv) · [Per SDS](by_doc.csv) · [Per theme](by_theme.csv) · [Source hashes](sources.json) · [Local archive checksum](evidence.sha256). The local archive includes provider responses and supplier material. Keep it outside public releases.']
    (report/'README.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    render()
