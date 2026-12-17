"""Version-owned reporting for sparse scopes, including unassigned LGK cases."""
from collections import defaultdict
import json
import math
from pathlib import Path
import statistics

from src.evaluation.comparison_reporting import aggregate, summarize_runs, table


def finite_mean(values):
    values = [value for value in values if isinstance(value,(int,float)) and math.isfinite(value)]
    return statistics.fmean(values) if values else None


def summary(rows):
    docs=defaultdict(lambda:defaultdict(list))
    for row in rows:
        docs[row['doc_id']][row['section']].append(row['accuracy'])
    section_means={doc:[finite_mean(values) for values in sections.values()] for doc,sections in docs.items()}
    return dict(summarize_runs(rows),
                macro_document_section_accuracy=finite_mean(finite_mean(values) for values in section_means.values()),
                macro_request_accuracy=finite_mean(row['accuracy'] for row in rows),
                content_rate_defined_requests=sum(isinstance(row.get('accuracy'),(int,float)) and math.isfinite(row['accuracy']) for row in rows),
                content_rate_undefined_requests=sum(not isinstance(row.get('accuracy'),(int,float)) or not math.isfinite(row['accuracy']) for row in rows),
                sections=sorted({row['section'] for row in rows}),modes=sorted({row['mode'] for row in rows}),
                strategies=sorted({row['strategy'] for row in rows}))


def macro_and_paired(runs):
    groups=defaultdict(list)
    for row in runs:
        groups[(row['model'],row.get('prompt_layout',''),row.get('prompt_variant','baseline'),row.get('structured_output',False))].append(row)
    labels=lambda key:dict(zip(['model','prompt_layout','prompt_variant','structured_output'],key))
    macro=[dict(labels(key),**summary(rows)) for key,rows in sorted(groups.items())]
    strata=defaultdict(dict);ambiguous=set()
    for key,rows in groups.items():
        index={}
        for row in rows:
            identity=tuple(row[name] for name in ['doc_id','section','mode','strategy','repetition'])
            if identity in index:
                ambiguous.add(key[:2])
            index[identity]=row
        strata[key[:2]][key]=index
    paired=[]
    for stratum,variants in sorted(strata.items()):
        if stratum in ambiguous:
            paired.extend(dict(labels(key),pairing_available=False,excluded_successful_requests=len(index),
                               pairing_warning='Duplicate request identities; no paired score computed',**summary([])) for key,index in sorted(variants.items()))
            continue
        common=set.intersection(*(set(index) for index in variants.values()))
        for key,index in sorted(variants.items()):
            paired.append(dict(labels(key),pairing_available=True,excluded_successful_requests=len(index)-len(common),
                               **summary([index[item] for item in sorted(common)])))
    return macro,paired


METHOD = ('Thematic R2 scoped exact content units. Wrong/additional assertions count as FP and missing assertions as FN; '
          'no absent-optional TN credit, no PC/WV credit. Four themes retain the R2-r1-v2 engine. '
          'Seven additional themes protect narrative scope, statement codes/categories, package limits and LGK assignment ownership. '
          'Empty reference plus empty prediction has undefined content rates, separately reported projected JSON EM, and no fabricated perfect F1. '
          'Undefined content rates are excluded from macro means with explicit defined/undefined request counts. '
          'Schema failures are retained; API failures and missing references are excluded from content denominators.')


def write_comparison(requests,fields,output_dir,match_threshold,*,runs=None,policy):
    macro,paired=macro_and_paired(runs or [])
    report=dict(evaluation_policy=policy,scope='total',match_threshold=match_threshold,method=METHOD,
                macro_variants=macro,paired_variants=paired,by_document=aggregate(requests,fields,True),
                aggregated=aggregate(requests,fields,False),result_paths=sorted({row['result_path'] for row in requests}))
    lines=['# Thematic R2 evaluation comparison','',METHOD,'',
           '| Scope | Model | Requests | Defined content rates | Undefined | Content accuracy | Macro doc/section |',
           '| --- | --- | ---: | ---: | ---: | ---: | ---: |']
    fmt=lambda value:'n/a' if value is None else f'{value:.2%}'
    for scope,rows in [('available',macro),('paired',paired)]:
        for row in rows:
            lines.append('| '+' | '.join(map(str,[scope,row['model'],row['requests'],row['content_rate_defined_requests'],
                         row['content_rate_undefined_requests'],fmt(row['accuracy']),fmt(row['macro_document_section_accuracy'])]))+' |')
    lines.extend(['','## Per document','',table(report['by_document'],True),'','## Aggregated','',table(report['aggregated'],False),''])
    destination=Path(output_dir);destination.mkdir(parents=True,exist_ok=True)
    (destination/'evaluation_comparison.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
    (destination/'evaluation_comparison.md').write_text('\n'.join(lines))
    return report


def write_runs_markdown(path,runs):
    lines=['# Thematic R2 case results','',METHOD,'',
           '| Model | Document | Theme | Mode | Strategy | TP | FP | FN | F1 | Projected EM |',
           '| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |']
    for row in runs:
        f1=row.get('f1')
        value=f'{f1:.2%}' if isinstance(f1,(int,float)) and math.isfinite(f1) else 'n/a'
        fields=[row.get(key,'') for key in ['model','doc_id','section','mode','strategy','TP','FP','FN']]+[value,row.get('section_exact_matches',0)]
        lines.append('| '+' | '.join(str(item).replace('|','\\|') for item in fields)+' |')
    Path(path).write_text('\n'.join(lines)+'\n')
