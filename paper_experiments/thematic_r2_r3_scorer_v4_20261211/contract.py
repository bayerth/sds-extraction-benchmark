"""Reference-independent R2-r3 evaluation projection for unchanged model inputs."""
from collections import Counter,defaultdict
from copy import deepcopy
import json
import re

from paper_experiments.thematic_r2_r2_scorer_v2_20261211 import contract as previous
from src.evaluation.normalization import norm_text,content_units

ROOT=previous.ROOT
legacy=previous.legacy
REVISION='thematic-r2-r3-scorer-v4-20261211'
GT_REVISION='thematic-r2-r3-20261211'
FOUR,SEVEN,THEMES=previous.FOUR,previous.SEVEN,previous.THEMES
NARRATIVE,FIELDS,OWNER_FIELDS=previous.NARRATIVE,previous.FIELDS,previous.OWNER_FIELDS
parent,values,text=previous.parent,previous.values,previous.text
code_key,package_key,storage_code=previous.code_key,previous.package_key,previous.storage_code
heading_key=previous.heading_key
PPE='World_Personal_Protection_Measures'
STORAGE='World_Handling_and_Storage'

ALIASES={
 'Eye_and_Face_Protection':['Eye and face protection'],
 'Hand_Protection':['Handschutz','Remarks'],
 'Skin_and_Body_Protection':['Körperschutz'],
 'General_Protective_and_Hygiene_Measures':[
     'Hygiene measures','General Hygiene Considerations','Allgemeine Schutz- und Hygienemaßnahmen'],
 'Thermal_Hazards':['Thermal hazards','Thermal hazard protection'],
 'Other_Information':['Hinweise zu persönlicher Schutzausrüstung'],
}
DETAILS={heading_key(label):detail for label,detail in [
 ('Material','material'),('Suggested protective materials','material'),
 ('Break through time','breakthrough_time'),('Glove thickness','thickness'),
 ('Type of material','material'),('Material thickness','thickness'),
 ('Breakthrough times of the glove material','breakthrough_time')]}
CONDITION_HEADINGS=[
 'In case of contact through splashing',
 'In case of full contact',
 'Geeignete Materialen bei kurzfristigem Kontakt bzw. Spritzern (Empfohlen: Mindestens Schutzindex 2, entsprechend > 30 Minuten Permeationszeit nach EN 374)',
 'Geeignete Materialien auch bei längerem, direktem Kontakt (Empfohlen: Schutzindex 6, entsprechend > 480 Minuten Permeationszeit nach EN 374)',
]
SUMMARY_SCOPE='unheaded personal protective equipment summary'


def heading_context(value, *, source_heading=False):
    """Strip structural subsection numbering; retain every scientific qualifier."""
    result=str(value)
    if source_heading:
        result=re.sub(r'^\s*[78](?:\.\d+)+\.\s+', '', result)
    return norm_text(result)


def condition_key(value):
    value=heading_context(value,source_heading=True)
    # One finite source-typo alias in heading metadata, not arbitrary Text repair.
    if value.startswith('Geeignete Materialien bei kurzfristigem Kontakt bzw.'):
        value=value.replace('Geeignete Materialien bei kurzfristigem Kontakt',
                            'Geeignete Materialen bei kurzfristigem Kontakt',1)
    lookup={norm_text(label):norm_text(label) for label in CONDITION_HEADINGS}
    return lookup.get(value)


# Source-derived, finite whole-heading alias. It does not inspect Text, GT,
# document/model IDs or whether granting a match improves a score.
CONTROL_PARENT = heading_key('Begrenzung und Überwachung der Exposition')


def generic_exposure_parent(label):
    value=str(label).strip()
    match=re.fullmatch(r'(?:(?:ABSCHNITT|SECTION)\s+)?(\d+(?:\.\d+)*)(?:[.:])?\s+(.+)',value,re.I)
    if match:
        if match[1] not in {'8','8.2'}:
            return False
        value=match[2]
    return heading_key(value)==CONTROL_PARENT


def wrapper(theme,field,label):
    if theme==PPE and generic_exposure_parent(label):
        return True
    if previous.wrapper_heading(theme,field,label):
        return True
    key=heading_key(label)
    if theme==PPE:
        if key=='exposure controls':
            return True
        if key in {heading_key(value) for value in ALIASES.get(field,[])}:
            return True
        if field in ['Hand_Protection','Skin_and_Body_Protection'] and key=='skin hand protection':
            return True
        if field=='General_Protective_and_Hygiene_Measures' and key=='other protective equipment':
            return True
    return False


def merge_attribute(row,name,value):
    if name not in row:
        row[name]=value
    elif [norm_text(text(v)) for v in values(row[name])]!=[norm_text(text(v)) for v in values(value)]:
        conflict=name+': '+text(value)
        if conflict not in row.setdefault('Context_Conflict',[]):
            row['Context_Conflict'].append(conflict)


def semantic_scopes(row,field,theme):
    headings=values(row.get('Source_Headings',[]))
    heading_values={norm_text(label) for label in headings}
    candidates=[]
    for label in headings:
        if wrapper(theme,field,label):
            continue
        if theme==PPE and field=='Hand_Protection' and condition_key(label):
            merge_attribute(row,'Conditions',condition_key(label))
        elif theme==PPE and field=='Hand_Protection' and heading_key(label) in DETAILS:
            merge_attribute(row,'Protection_Detail',DETAILS[heading_key(label)])
        else:
            candidates.append(label)
    # Canonicalize existing explicit scope before comparing it with headings.
    if 'Context' in row:
        remaining=[]
        for label in values(row['Context']):
            if wrapper(theme,field,label):
                continue
            if theme==PPE and field=='Hand_Protection' and condition_key(label):
                merge_attribute(row,'Conditions',condition_key(label))
            elif theme==PPE and field=='Hand_Protection' and heading_key(label) in DETAILS:
                merge_attribute(row,'Protection_Detail',DETAILS[heading_key(label)])
            else:
                remaining.append(heading_context(label,source_heading=norm_text(label) in heading_values))
        if remaining:
            row['Context']=remaining
        else:
            del row['Context']
    if 'Conditions' in row:
        vals=[condition_key(v) or norm_text(v) for v in values(row['Conditions'])]
        row['Conditions']=vals[0] if len(vals)==1 else vals
    derived=previous.legacy.derived_context(theme,field,candidates)
    if 'Context' in derived:
        derived['Context']=[heading_context(v,source_heading=True) for v in values(derived['Context'])]
    for name,value in derived.items():
        merge_attribute(row,name,value)
    implicit=previous.legacy.FIELD_ROUTE.get(field) if theme=='World_First_Aid_Measures' else None
    if implicit and row.get('Exposure_Route')==implicit and not row.get('Context_Conflict'):
        del row['Exposure_Route']
    return row


def inline_rows(row,field,theme):
    """Move finite printed label prefixes to metadata; never infer missing values."""
    result=[]
    items=values(row.get('Text',[]))
    active_condition=None
    changed=False
    for index,item in enumerate(items):
        child=deepcopy(row);child['Text']=item
        if not isinstance(item,str):
            result.append(child);continue
        if theme==PPE and field=='Hand_Protection':
            if condition_key(item) and index+1<len(items) and isinstance(items[index+1],str):
                active_condition=item
                changed=True
                continue
            if active_condition:
                child.setdefault('Source_Headings',[]).append(active_condition)
                active_condition=None
                result.append(child)
                continue
            match=re.fullmatch(r'(In case of contact through splashing|In case of full contact)\s*:\s*'
                              r'(Material|Break through time|Glove thickness)\s*:\s*(.+)',item,re.S)
            if match:
                changed=True
                child['Text']=match[3]
                child.setdefault('Source_Headings',[]).extend([match[1],match[2]])
            else:
                match=re.fullmatch(r'(Suggested protective materials)\s*:\s*(.+)',item,re.S)
                if match:
                    changed=True
                    child['Text']=match[2]
                    child.setdefault('Source_Headings',[]).append(match[1])
        elif theme==STORAGE:
            match=re.fullmatch(r'(Static Accumulation Hazard|Portable Containers|Geeignete Materialien für Behälter|'
                              r'Weitere Angaben zu den Lagerbedingungen|Lagerklasse gemäß TRGS 510 '
                              r'\(ursprünglich VCI, Deutschland\))\s*:\s*(.+)',item,re.S)
            if match:
                changed=True
                child['Text']=match[2]
                label=match[1]
                headings=child.setdefault('Source_Headings',[])
                if label not in headings:
                    headings.append(label)
        result.append(child)
    return result if changed else [deepcopy(row)]


def canonical_field(field,row,theme):
    if theme!=STORAGE:
        return field
    keys={heading_key(value) for value in values(row.get('Source_Headings',[]))}
    safe={'precautions for safe handling','advice on safe handling',
          heading_key('Schutzmaßnahmen zur sicheren Handhabung')}
    storage={'conditions for safe storage','conditions for safe storage including any incompatibilities',
             heading_key('Bedingungen zur sicheren Lagerung unter Berücksichtigung von Unverträglichkeiten')}
    # Only the two overloaded whole-block slots are aliases under a matching
    # printed parent. Specific end-use/hygiene/incompatibility slots stay separate.
    if field in ['Safe_Handling','Handling_and_Storage'] and keys&safe:
        if 'static accumulation hazard' in keys:
            return 'Fire_and_Explosion_Prevention'
        return 'Safe_Handling'
    if field in ['Storage_Conditions','Handling_and_Storage'] and keys&storage:
        if 'consideration of other advice' in keys or 'flammability class' in keys:
            return 'Other_Information'
        return 'Storage_Conditions'
    return field


def owner(row):
    result=json.loads(previous.owner(row))
    if row.get('Context_Conflict'):
        result['Context_Conflict']=[norm_text(value) for value in values(row['Context_Conflict'])]
    return json.dumps(result,sort_keys=True,ensure_ascii=False)


def summary_rows(body):
    """Preserve repeated generic PPE summaries without guessing their topics.

    Explicit 8.3 generic summary headings identify an unheaded source block.
    Unnumbered generic headings need exact repeated-content evidence in the
    same answer's earlier Exposure Controls block. No opposite-side data is used.
    """
    earlier=defaultdict(Counter)
    for field,rows in body.items():
        if field not in FIELDS[PPE]:
            continue
        for row in rows if isinstance(rows,list) else [rows]:
            if not isinstance(row,dict):
                continue
            if any(heading_key(label)=='exposure controls' for label in values(row.get('Source_Headings',[]))):
                earlier[field].update(content_units(row.get('Text')))
    earlier_all=sum(earlier.values(),Counter())
    selected=set()
    for field,rows in body.items():
        if field not in FIELDS[PPE]:
            continue
        for index,row in enumerate(rows if isinstance(rows,list) else [rows]):
            if not isinstance(row,dict):
                continue
            if values(row.get('Context',[]))==[SUMMARY_SCOPE]:
                selected.add((field,index));continue
            headings=values(row.get('Source_Headings',[]))
            if not headings or {heading_key(label) for label in headings}!={'personal protective equipment'}:
                continue
            if any(key in row for key in OWNER_FIELDS):
                continue
            explicit=any(re.fullmatch(r'8\.3\.\s+Personal Protective Equipment',str(label),re.I) for label in headings)
            units=content_units(row.get('Text'))
            repeat=bool(units) and not (units-(earlier_all if field=='Other_Information' else earlier[field]))
            if explicit or repeat:
                selected.add((field,index))
    return selected


def project(data,theme):
    if theme not in [PPE,STORAGE]:
        return previous.project(data,theme)
    if not isinstance(data,dict) or not isinstance(data.get(theme),dict):
        return previous.project(data,theme)
    result=deepcopy(data)
    body={}
    summaries=summary_rows(result[theme]) if theme==PPE else set()
    for field,raw in result[theme].items():
        if field not in FIELDS[theme]:
            body[field]=raw;continue
        for index,item in enumerate(raw if isinstance(raw,list) else [raw]):
            row=deepcopy(item) if isinstance(item,dict) else {'Text':item}
            for child in inline_rows(row,field,theme):
                target=canonical_field(field,child,theme)
                if (field,index) in summaries:
                    target='Other_Information'
                    child['Context']=SUMMARY_SCOPE
                body.setdefault(target,[]).append(semantic_scopes(child,target,theme))
    result[theme]=body
    return result,[]
