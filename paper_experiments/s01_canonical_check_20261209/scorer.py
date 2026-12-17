"""Version-owned S01 canonical-content evaluation, independent of source language.

No target names, countries, caption strings, telephone numbers or GT values are
hard-coded. Identifiers remain role-scoped; repeated entities cannot donate
contact values. Outline/schema/JSON EM are separate from content measures.
"""
from collections import Counter,defaultdict
from copy import deepcopy
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.evaluation.field_evaluation import Evaluation
from src.evaluation.normalization import norm_text,content_units,exact_match
from src.evaluation.record_alignment import assignment

SECTION='01_IDENTIFICATION'
REVISION='s01-canonical-r1-20261209'
EVALUATION_POLICY='record-aligned-s01-canonical-content-v1'
FACT_POLICY='s01-canonical-scoped-facts-v1'
RECORDS={'Product_Identifiers','Suppliers','Emergency_Contacts','Competent_Person_Responsible'}
TEXTS={'Identified_Uses','Uses_Advised_Against','Restrictions_On_Use','Other_Information'}
METADATA={'Identifier_Type','Context_Label','Label'}

def key(value):return norm_text(value).rstrip(':') if isinstance(value,str) else None if value is None else json.dumps(value,sort_keys=True,ensure_ascii=False)
def empty(value):return value is None or value=='' or value==[] or value=={}
def address_key(value):
    text=re.sub(r'[\s,]+',' ',key(value or '')).strip()
    return re.sub(r'\b([A-Z]{2})-\s+(?=\d)',r'\1-',text)

def address_projection(value,country_literals):
    """Move only already present, explicitly supplied country text within one record."""
    text=address_key(value);fragments=[]
    for country in sorted(set(country_literals),key=lambda v:(-len(v),v)):
        literal=norm_text(country)
        if re.fullmatch(r'[A-Z]{1,3}',literal):continue
        pattern=r'(?<!\w)'+re.escape(literal)+r'\.?(?!\w)'
        if re.search(pattern,text,re.I):
            text=re.sub(pattern,' ',text,flags=re.I);fragments.append(literal)
    return address_key(text)+(' '+','.join(sorted(fragments)) if fragments else '')

def prepare_record(field,record):
    row=deepcopy(record) if isinstance(record,dict) else {'Invalid_Record':record}
    row={k:v for k,v in row.items() if not empty(v)}
    if field=='Suppliers':
        address=row.get('Address','');country=row.get('Country_or_Region')
        if isinstance(address,str) and isinstance(country,str):
            if re.search(r'(?<!\w)'+re.escape(country)+r'(?!\w)',address,re.I):
                row.pop('Country_or_Region')
            elif not re.fullmatch(r'[A-Z]{1,3}',country):
                row['Address']=address+', '+country
                row.pop('Country_or_Region')
    if field=='Emergency_Contacts' and isinstance(row.get('Telephone'),str):
        # Lossless duplicate qualifier removal only when the SAME record also
        # supplies its explicit semantic field. Never remove digits/trunk (0).
        match=re.fullmatch(r'(.*\d)\s*\(([^\d)][^)]*)\)\s*',row['Telephone'])
        if match and any(key(row.get(k))==key(match[2]) for k in ['Coverage','Restrictions','Availability']):row['Telephone']=match[1].strip()
    return row

def resolve(document,pointer):
    value=document
    for token in pointer.split('/')[1:]:
        token=token.replace('~1','/').replace('~0','~')
        value=value[int(token)] if isinstance(value,list) else value[token]
    return value

def contract_errors(document):
    errors=[]
    root=document.get(SECTION,{}) if isinstance(document,dict) else {}
    root=root if isinstance(root,dict) else {}
    def walk(nodes,inherited_number=None):
        if not isinstance(nodes,list):return
        for node in nodes:
            if not isinstance(node,dict):continue
            targets=node.get('Targets',[])
            if not isinstance(targets,list):continue
            if node.get('Source_Tags') and not targets:errors.append('A source country badge needs owned content targets')
            for pointer in targets:
                if not isinstance(pointer,str):continue
                if not pointer.startswith('/'+SECTION+'/') or 'Source_Outline'in pointer.split('/'):
                    errors.append('Outline target must reference this section content: '+pointer);continue
                try:resolve(document,pointer)
                except (KeyError,IndexError,ValueError,TypeError):errors.append('Unresolved outline target: '+pointer)
                number=node.get('Number',inherited_number)
                if number and pointer.split('/')[2]!=number:errors.append('Outline number/target scope disagree: '+pointer)
            walk(node.get('Groups',[]),node.get('Number',inherited_number))
    walk(root.get('Source_Outline',[]))
    return errors

def compatible(field,p,r,ps,rs):
    """Identity evidence excludes scored phone/email/value fields."""
    if field=='Suppliers':
        if key(p.get('Name'))!=key(r.get('Name')) or not r.get('Name'):return False
        repeated=sum(key(v.get('Name'))==key(r['Name']) for v in rs)>1 or sum(key(v.get('Name'))==key(r['Name']) for v in ps)>1
        if not repeated:return True
        return bool(r.get('Address') and p.get('Address') and address_key(p['Address'])==address_key(r['Address']))
    if field=='Product_Identifiers':
        if len(ps)==len(rs)==1:return True
        return bool(r.get('Identifier_Type') and key(p.get('Identifier_Type'))==key(r['Identifier_Type']))
    if field=='Emergency_Contacts':
        org=key(r.get('Organization',''));po=key(p.get('Organization',''))
        if org!=po:return False
        same_r=[v for v in rs if key(v.get('Organization',''))==org];same_p=[v for v in ps if key(v.get('Organization',''))==org]
        if len(same_r)==len(same_p)==1:return True
        # A recipient/context discriminator is needed when organization repeats.
        context=lambda v:(key(v.get('Context_Label','')),key(v.get('Restrictions','')))
        return context(p)==context(r) and sum(context(v)==context(r) for v in same_r)==1 and sum(context(v)==context(p) for v in same_p)==1
    if field=='Competent_Person_Responsible':
        if len(ps)==len(rs)==1:return not(p.get('Name') and r.get('Name') and key(p['Name'])!=key(r['Name']))
        return bool(r.get('Name') and key(p.get('Name'))==key(r['Name']))
    return False

def align(field,ps,rs):
    n,m=len(rs),len(ps)
    if not n:return []
    weights=[[1 if compatible(field,p,r,ps,rs) else -10000 for p in ps]+[0]*n for r in rs]
    return [(i,j) for i,j in assignment(weights) if j<m and weights[i][j]>0]

def country_context_path(owners):return '/'+SECTION+'/@country-context/'+json.dumps(sorted(set(owners)),ensure_ascii=False)

def country_tags(document,mapping=None):
    """Literal badge values are content; pointer spelling/labels are metadata.

    Exact country-code aliases inside the same owner are counted once. This
    never expands M/GB/IRL or transfers a code to another source owner/group.
    """
    root=document.get(SECTION,{}) if isinstance(document,dict) else {};root=root if isinstance(root,dict) else {};facts=Counter()
    def owner(pointer):
        match=re.match(r'(.+?/(?:'+ '|'.join(sorted(RECORDS))+r')/\d+)(?:/|$)',pointer)
        prefix=match[1] if match else pointer
        if mapping is None:return prefix
        if match:return mapping.get(prefix,'/unmatched-prediction'+prefix)
        return prefix
    def walk(nodes):
        if not isinstance(nodes,list):return
        for node in nodes:
            if not isinstance(node,dict):continue
            targets=node.get('Targets',[]);tags=node.get('Source_Tags',[])
            if isinstance(targets,list) and isinstance(tags,list):
                owners=[]
                for pointer in targets:
                    if not isinstance(pointer,str):continue
                    try:resolve(document,pointer)
                    except (KeyError,IndexError,ValueError,TypeError):owners.append('/invalid-target'+pointer);continue
                    owners.append(owner(pointer))
                path=country_context_path(owners or ['/unscoped'])
                for tag in tags:
                    if isinstance(tag,str):facts[path,norm_text(tag)]=1
            walk(node.get('Groups',[]))
    walk(root.get('Source_Outline',[]));return facts

def compare_data(prediction,reference):
    p=prediction if isinstance(prediction,dict) else {};r=reference if isinstance(reference,dict) else {}
    pg=p.get(SECTION,{}) if isinstance(p.get(SECTION,{}),dict) else {};rg=r.get(SECTION,{}) if isinstance(r.get(SECTION,{}),dict) else {}
    expected=Counter();predicted=Counter();records=[];pointer_map={};metadata_errors=[]
    def add(target,path,value):
        if empty(value):return
        if isinstance(value,list):
            for item in value:add(target,path,item)
        elif isinstance(value,dict):
            for name,child in sorted(value.items()):add(target,path+'/'+name,child)
        else:target[path,norm_text(str(value))]+=1
    scopes={'section'}|{k for k in set(pg)|set(rg) if re.fullmatch(r'1\.\d+',k)}
    for scope in sorted(scopes):
        pd=pg if scope=='section' else pg.get(scope,{});rd=rg if scope=='section' else rg.get(scope,{})
        pd=pd if isinstance(pd,dict) else {};rd=rd if isinstance(rd,dict) else {}
        base='/'+SECTION+('' if scope=='section' else '/'+scope)
        fields=set(pd)|set(rd)
        fields-={'Source_Outline'}|{f for f in fields if re.fullmatch(r'1\.\d+',f)}
        for field in sorted(fields):
            if field not in RECORDS:
                add(predicted,base+'/'+field,pd.get(field));add(expected,base+'/'+field,rd.get(field));continue
            original_p=pd.get(field,[]) if isinstance(pd.get(field,[]),list) else [];original_r=rd.get(field,[]) if isinstance(rd.get(field,[]),list) else []
            ps=[prepare_record(field,v) for v in original_p];rs=[prepare_record(field,v) for v in original_r]
            pairs=align(field,ps,rs);matched=dict(pairs);used={j for _,j in pairs}
            for i,truth in enumerate(rs):
                j=matched.get(i);value=ps[j] if j is not None else {}
                rp=f'{base}/{field}/{i}';pp=f'{base}/{field}/{j}' if j is not None else None
                if pp:pointer_map[pp]=rp
                for name in sorted(set(truth)|set(value)):
                    if name in METADATA:
                        if key(value.get(name))!=key(truth.get(name)):metadata_errors.append(dict(reference=rp+'/'+name,prediction=pp,name=name,expected=truth.get(name),actual=value.get(name)))
                        continue
                    tv,pv=truth.get(name),value.get(name)
                    countries=[]
                    if field=='Suppliers' and name=='Address':
                        for raw in [original_r[i],original_p[j] if j is not None else {}]:
                            if isinstance(raw,dict) and isinstance(raw.get('Country_or_Region'),str):countries.append(raw['Country_or_Region'])
                    if name in ['Address','Organization_Site']:
                        if isinstance(tv,str):tv=address_projection(tv,countries) if countries else address_key(tv)
                        if isinstance(pv,str):pv=address_projection(pv,countries) if countries else address_key(pv)
                    path=country_context_path([rp]) if name=='Country_or_Region' and (isinstance(tv,str) and re.fullmatch(r'[A-Z]{1,3}',tv) or isinstance(pv,str) and re.fullmatch(r'[A-Z]{1,3}',pv)) else rp+'/'+name
                    add(expected,path,tv);add(predicted,path,pv)
                records.append(dict(table=base+'/'+field,reference_index=i,prediction_index=j,status='matched' if j is not None else 'missing',complete=j is not None and value==truth))
            for j,value in enumerate(ps):
                if j not in used:
                    pointer_map[f'{base}/{field}/{j}']=f'{base}/{field}/extra:{j}'
                    if not value:add(predicted,f'{base}/{field}/extra:{j}/Empty_Record','<empty record>')
                    for name,v in value.items():add(predicted,f'{base}/{field}/extra:{j}/'+name,v)
                    records.append(dict(table=base+'/'+field,reference_index=None,prediction_index=j,status='extra',complete=False))
            if field in pd and not isinstance(pd[field],list):add(predicted,base+'/'+field+'/Invalid_Type',pd[field])
    # Unexpected top-level data must not disappear merely because the section exists.
    for name,value in p.items():
        if name!=SECTION:add(predicted,'/Unexpected/'+name,value)
    # Union only declared same-owner country-code projections, not general facts.
    predicted|=country_tags(p,pointer_map);expected|=country_tags(r)
    return predicted,expected,records,pointer_map,metadata_errors

def outline_facts(document,pointer_map=None):
    facts=Counter();pointer_map=pointer_map or {}
    def mapped(pointer):
        for prefix in sorted(pointer_map,key=len,reverse=True):
            if pointer==prefix or pointer.startswith(prefix+'/'):return pointer_map[prefix]+pointer[len(prefix):]
        return pointer
    def walk(nodes,parent=''):
        if not isinstance(nodes,list):facts[parent,'invalid',str(nodes)]+=1;return
        occurrence=Counter()
        for node in nodes:
            if not isinstance(node,dict):facts[parent,'invalid',str(node)]+=1;continue
            identity=(key(node.get('Number','')),key(node.get('Label','')));index=occurrence[identity];occurrence[identity]+=1
            path=parent+'/'+json.dumps(identity,ensure_ascii=False)+f'#{index}'
            facts[path,'node','present']+=1
            targets=node.get('Targets',[]);tags=node.get('Source_Tags',[])
            if not isinstance(targets,list):targets=[targets]
            if not isinstance(tags,list):tags=[tags]
            for target in targets:facts[path,'target',mapped(target) if isinstance(target,str) else key(target)]+=1
            for tag in tags:facts[path,'source_tag',key(tag)]+=1
            walk(node.get('Groups',[]),path)
    root=document.get(SECTION,{}) if isinstance(document,dict) else {};root=root if isinstance(root,dict) else {};walk(root.get('Source_Outline',[]));return facts

def structure(prediction,reference,pointer_map):
    p=outline_facts(prediction,pointer_map);r=outline_facts(reference);tp=sum((p&r).values());fp=sum((p-r).values());fn=sum((r-p).values())
    proot=prediction.get(SECTION,{}) if isinstance(prediction,dict) else {};rroot=reference.get(SECTION,{}) if isinstance(reference,dict) else {}
    proot=proot if isinstance(proot,dict) else {};rroot=rroot if isinstance(rroot,dict) else {}
    return dict(outline_tp=tp,outline_fp=fp,outline_fn=fn,outline_f1=2*tp/(2*tp+fp+fn) if tp else 0,outline_exact_match=int(exact_match(proot.get('Source_Outline'),rroot.get('Source_Outline'))),contract_errors=contract_errors(prediction))

def evaluate_fields(prediction,reference,schema=None,threshold=1.0,policy=EVALUATION_POLICY):
    if policy!=EVALUATION_POLICY or threshold!=1.0:raise ValueError('Use the explicit S01 canonical policy and exact threshold')
    if schema and schema.get('schema_revision')!=REVISION:raise ValueError('Unexpected canonical S01 schema')
    p,r,records,mapping,role_errors=compare_data(prediction,reference);common=p&r;result=Evaluation()
    inverse={r:p for p,r in mapping.items()}
    def prediction_path(path):
        for prefix in sorted(inverse,key=len,reverse=True):
            if path==prefix or path.startswith(prefix+'/'):return inverse[prefix]+path[len(prefix):]
        return path
    for outcome,values in [('TP',common),('FP',p-common),('FN',r-common)]:
        for (path,value),count in sorted(values.items()):
            for number in range(count):result.add(path+f'[{number}]',value if outcome!='FN' else None,value if outcome!='FP' else None,outcome!='FN',outcome!='FP',forced=outcome,prediction_field=prediction_path(path),reference_field=path)
    result.records=records
    for row in records:result.counts[{'matched':'matched_records','missing':'missing_records','extra':'extra_records'}[row['status']]]+=1;result.counts['complete_records']+=row['complete']
    result.counts['reordered_records']=sum(r['status']=='matched' and r['reference_index']!=r['prediction_index'] for r in records)
    result.counts.update(evaluated_sections=1,section_exact_matches=int(exact_match(prediction,reference)))
    result.counts['metadata_role_errors']=len(role_errors)
    result.counts.update({k:v for k,v in structure(prediction,reference,mapping).items() if k!='contract_errors'})
    result.counts['contract_error_count']=len(contract_errors(prediction))
    return result

def evaluate_fact_based(prediction,reference,policy=FACT_POLICY):
    if policy!=FACT_POLICY:raise ValueError('Unexpected S01 fact policy')
    p,r,_,mapping,role_errors=compare_data(prediction,reference)
    def units(counter):
        out=Counter()
        for (path,value),count in counter.items():
            for unit,n in content_units(value).items():out[path,unit]+=count*n
        return out
    pu,ru=units(p),units(r);common=pu&ru;details=[]
    for outcome,values in [('TP',common),('FP',pu-common),('FN',ru-common)]:
        for (path,value),n in sorted(values.items()):
            details.extend(dict(outcome=outcome,reference=value if outcome!='FP' else None,prediction=value if outcome!='FN' else None,reference_path=path if outcome!='FP' else None,prediction_path=path if outcome!='FN' else None,method='canonical_entity_field') for _ in range(n))
    c=Counter(d['outcome'] for d in details);tp,fp,fn=[c[k] for k in ['TP','FP','FN']];div=lambda a,b:a/b if b else None
    return dict(fact_based_policy=FACT_POLICY,fact_based_tp=tp,fact_based_fp=fp,fact_based_fn=fn,reference_facts=tp+fn,fact_based_precision=div(tp,tp+fp),fact_based_recall=div(tp,tp+fn),fact_based_f1=div(2*tp,2*tp+fp+fn),metadata_role_errors=len(role_errors),**structure(prediction,reference,mapping),details=details)
