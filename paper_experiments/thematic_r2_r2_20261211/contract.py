"""Reference-independent sparse R2 representations for all eleven themes."""
from copy import deepcopy
import json
import re

from paper_experiments.thematic_r2_r1_20261211 import contract_v2 as parent
from paper_experiments.thematic_r4_20261211 import build as source
from src.evaluation.normalization import norm_text

ROOT = parent.ROOT
REVISION = 'thematic-r2-r2-20261211'
FOUR = tuple(parent.THEMES)
SEVEN = tuple(source.THEMES.values())
THEMES = (*FOUR, *SEVEN)
NARRATIVE = tuple(theme for theme in SEVEN if theme not in ['World_GHS_Labeling', 'DE_TRGS_510_Storage_class'])
FIELDS = {theme: source.fields(section) for section, theme in source.THEMES.items() if theme in NARRATIVE}
values, text = parent.values, parent.text
CONTEXT_FIELDS = {
    'Exposure_Route': ['inhalation', 'skin_contact', 'eye_contact', 'ingestion'],
    'Effect_Type': ['acute_effects', 'overexposure_signs'],
    'Audience': ['non_emergency_personnel', 'emergency_responders'],
    'Spill_Size': ['small', 'large'],
    'Protection_Detail': ['material', 'thickness', 'breakthrough_time'],
    'Rating_Dimension': ['health', 'flammability', 'instability'],
}
OWNER_FIELDS = (*CONTEXT_FIELDS, 'Context', 'Material', 'Conditions')


def heading_key(value):
    value = re.sub(r'^\s*\d+(?:\.\d+)*(?:[.]|\s)\s*', '', str(value))
    return re.sub(r'[^a-z0-9äöüß]+', ' ', value.casefold()).strip()


# These are topical wrappers already represented by the thematic field itself.
# Unknown subordinate headings remain Context instead of being silently erased.
GENERIC = {
    'description of first aid measures', 'description of necessary first aid measures',
    'beschreibung der erste hilfe maßnahmen', 'general first aid information',
    'most important symptoms and effects acute and delayed',
    'most important symptoms and effects both acute and delayed',
    'most important symptoms effects acute and delayed',
    'wichtigste akute und verzögert auftretende symptome und wirkungen',
    'wichtigste akute und verzögerte symptome und auswirkungen',
    'symptoms', 'general advice', 'general notes',
    'indication of any immediate medical attention and special treatment needed',
    'indication of immediate medical attention and special treatment needed if necessary',
    'medical attention or special treatment needed',
    'hinweise auf ärztliche soforthilfe oder spezialbehandlung',
    'notes to physician', 'notes to physicians', 'note to physicians',
    'protection of first aiders',
    'personal precautions protective equipment and emergency procedures',
    'personenbezogene vorsichtsmaßnahmen schutzausrüstungen und in notfällen anzuwendende verfahren',
    'personal precautions', 'environmental precautions', 'umweltschutzmaßnahmen',
    'methods and material for containment and cleaning up',
    'methods and materials for containment and cleaning up',
    'cleanup and containment methods and materials',
    'methoden und material für rückhaltung und reinigung',
    'advice on how to contain a spill', 'methods for containment',
    'advice on how to clean up a spill', 'methods for cleaning up',
    'reference to other sections', 'verweis auf andere abschnitte',
    'emergency procedures', 'other information', 'further information',
    'advice for firefighters', 'specific methods',
    'special protective actions for fire fighters', 'hinweise für die brandbekämpfung',
    'special protective equipment for firefighters', 'special protective equipment for fire fighters',
    'besondere schutzausrüstung', 'extinguishing media', 'löschmittel',
    'suitable extinguishing media', 'geeignete löschmittel',
    'unsuitable extinguishing media', 'aus sicherheitsgründen ungeeignete löschmittel',
    'special hazards arising from the substance or mixture',
    'specific hazards arising from the substance or mixture',
    'specific hazards arising from the chemical', 'specific hazards',
    'besonders vom stoff oder gemisch ausgehende gefahren',
    'besondere vom stoff oder gemisch ausgehende gefahren',
    'besondere von dem betreffenden stoff oder gemisch ausgehende gefahren',
    'specific hazards during firefighting', 'specific hazards during fire fighting',
    'hazardous combustion products', 'hazardous thermal decomposition products',
    'precautions for safe handling', 'advice on safe handling',
    'schutzmaßnahmen zur sicheren handhabung',
    'conditions for safe storage', 'conditions for safe storage including any incompatibilities',
    'bedingungen zur sicheren lagerung unter berücksichtigung von unverträglichkeiten',
    'storage conditions', 'further information on storage conditions',
    'specific end use s', 'spezifische endanwendungen',
    'skin protection', 'hand protection', 'body protection', 'other skin protection',
    'other protection measures', 'nfpa 704 national fire protection association',
}
ROUTES = {'eye contact': 'eye_contact', 'augenkontakt': 'eye_contact',
          'skin contact': 'skin_contact', 'hautkontakt': 'skin_contact',
          'inhalation': 'inhalation', 'einatmen': 'inhalation',
          'ingestion': 'ingestion', 'verschlucken': 'ingestion'}
FIELD_ROUTE = {'Following_Inhalation': 'inhalation', 'Following_Skin_Contact': 'skin_contact',
               'Following_Eye_Contact': 'eye_contact', 'Following_Ingestion': 'ingestion'}


def route_from_heading(key):
    key = re.sub(r'^(?:first aid measures after|following|nach|in case of) ', '', key)
    if key in ['if inhaled', 'if swallowed']:
        return 'inhalation' if key == 'if inhaled' else 'ingestion'
    return ROUTES.get(key)


def derived_context(theme, field, headings):
    result, residual = {}, []
    for heading in values(headings):
        key = heading_key(heading)
        route = route_from_heading(key)
        if theme == 'World_First_Aid_Measures' and field == 'Symptoms' and route:
            result['Exposure_Route'] = route
        elif field in FIELD_ROUTE and route:
            if route != FIELD_ROUTE[field]:
                result['Exposure_Route'] = route
        elif field == 'Symptoms' and key in ['potential acute health effects', 'over exposure signs symptoms']:
            result['Effect_Type'] = 'acute_effects' if key.startswith('potential') else 'overexposure_signs'
        elif field == 'Personal_Precautions' and key in ['for non emergency personnel', 'for emergency responders']:
            result['Audience'] = 'non_emergency_personnel' if 'non emergency' in key else 'emergency_responders'
        elif field in ['Cleaning_Up', 'Containment'] and key in ['small spill', 'large spill']:
            result['Spill_Size'] = key.split()[0]
        elif field == 'Hand_Protection' and key in ['type of material', 'material thickness', 'breakthrough times of the glove material']:
            result['Protection_Detail'] = {'type of material': 'material', 'material thickness': 'thickness', 'breakthrough times of the glove material': 'breakthrough_time'}[key]
        elif field == 'Fire_Ratings' and key in ['health', 'flammability', 'instability']:
            result['Rating_Dimension'] = key
        elif key in GENERIC or key == heading_key(field):
            continue
        else:
            residual.append(heading)
    if residual:
        result['Context'] = residual
    return result


def owner(row):
    result = {}
    for name in OWNER_FIELDS:
        if name in row:
            result[name] = [norm_text(text(item)) for item in values(row[name])]
    return json.dumps(result, sort_keys=True, ensure_ascii=False)


def narrative_rows(field, raw, theme):
    rows = raw if isinstance(raw, list) else [raw]
    result = []
    for item in rows:
        row = deepcopy(item) if isinstance(item, dict) else {'Text': item}
        derived = derived_context(theme, field, row.get('Source_Headings', []))
        for name, value in derived.items():
            if name not in row:
                row[name] = value
            elif [norm_text(text(v)) for v in values(row[name])] != [norm_text(text(v)) for v in values(value)]:
                row.setdefault('Context_Conflict', []).append(name + ': ' + text(value))
        result.append(row)
    return result


CODE = r'(?:EUH|H|P)\d{3}[a-z]*(?:\s*\+\s*(?:EUH|H|P)\d{3}[a-z]*)*'


def code_key(value):
    return re.sub(r'\s*\+\s*', '+', value.strip()) if isinstance(value, str) and re.fullmatch(CODE, value.strip()) else value


def statement(row):
    if not isinstance(row, dict):
        row = {'Text': row}
    row = deepcopy(row)
    if isinstance(row.get('Code'), str):
        row['Code'] = code_key(row['Code'])
    body = row.get('Text')
    match = re.fullmatch(r'(' + CODE + r')(?:\s+[-:–]\s*|\s+)(.+)', body, re.S) if isinstance(body, str) else None
    if match and ('Code' not in row or row['Code'] == code_key(match[1])):
        row['Code'], row['Text'] = code_key(match[1]), match[2]
    if isinstance(row.get('Category'), str):
        row['Category'] = row['Category'].strip().casefold()
    return row


def package_key(value):
    if not isinstance(value, str):
        return text(value)
    pattern = r'(?:Labelling of packages where the contents do not exceed\s+|(?:≤|<=)\s*)(\d+(?:[.,]\d+)?)\s*(ml|mL|L)'
    match = re.fullmatch(pattern, value.strip())
    if match:
        return 'maximum:' + match[1] + ':' + ('mL' if match[2] in ['ml', 'mL'] else match[2])
    return norm_text(value)


def project(data, theme):
    if theme in FOUR:
        return parent.project(data, theme)
    if theme not in SEVEN:
        raise ValueError('Unknown thematic profile: ' + theme)
    if not isinstance(data, dict):
        return {'Unmapped': {'Invalid_Document': data}}, ['Non-object answer']
    result = deepcopy(data)
    body = result.get(theme)
    if not isinstance(body, dict):
        return result, []
    if theme in NARRATIVE:
        for field, raw in list(body.items()):
            if field in FIELDS[theme]:
                body[field] = narrative_rows(field, raw, theme)
    elif theme == 'World_GHS_Labeling':
        for field in ['Hazard_Statements', 'Precautionary_Statements']:
            if field in body:
                body[field] = [statement(row) for row in values(body[field])]
    return result, []
