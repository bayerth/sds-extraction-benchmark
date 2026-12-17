"""Bounded, symmetric canonicalization for frozen thematic R2-r2 inputs."""
from copy import deepcopy
import re

from paper_experiments.thematic_r2_r2_20261211 import contract as legacy
from src.evaluation.normalization import norm_text

ROOT, REVISION = legacy.ROOT, legacy.REVISION
SCORER_REVISION = 'thematic-r2-r2-scorer-v2-20261211'
FOUR, SEVEN, THEMES = legacy.FOUR, legacy.SEVEN, legacy.THEMES
NARRATIVE, FIELDS, OWNER_FIELDS = legacy.NARRATIVE, legacy.FIELDS, legacy.OWNER_FIELDS
parent, values, text = legacy.parent, legacy.values, legacy.text
owner, code_key, package_key = legacy.owner, legacy.code_key, legacy.package_key
heading_key = legacy.heading_key

# The old whitelist was not normalized with the same casefolding as input labels
# (notably German sharp-s). Normalize the finite vocabulary, not arbitrary text.
GENERIC = frozenset(heading_key(value) for value in legacy.GENERIC)
ROOT_HEADINGS = {
    'World_First_Aid_Measures': (4, ['First aid measures', 'Erste-Hilfe-Maßnahmen']),
    'World_Firefighting_Measures': (5, ['Firefighting measures', 'Fire-fighting measures',
                                      'Maßnahmen zur Brandbekämpfung']),
    'World_Accidental_Release_Measures': (6, ['Accidental release measures',
                                           'Maßnahmen bei unbeabsichtigter Freisetzung']),
    'World_Handling_and_Storage': (7, ['Handling and storage', 'Handhabung und Lagerung']),
    'World_Personal_Protection_Measures': (8, ['Exposure controls/personal protection',
                                             'Begrenzung und Überwachung der Exposition/Persönliche Schutzausrüstungen']),
}
PPE_PARENTS = frozenset(heading_key(value) for value in [
    'Individual protection measures (personal protective equipment)',
    'Individual protection measures, such as personal protective equipment',
    'Individual protection measures', 'Personal protective equipment',
    'Personal protection equipment', 'Persönliche Schutzausrüstung',
    'Individuelle Schutzmaßnahmen',
    'Individuelle Schutzmaßnahmen, zum Beispiel persönliche Schutzausrüstung',
])
PPE_FIELD_HEADINGS = {
    'Eye_and_Face_Protection': frozenset(heading_key(value) for value in [
        'Eye/face protection', 'Eye protection', 'Augen-/Gesichtsschutz', 'Augenschutz']),
    'Respiratory_Protection': frozenset(heading_key(value) for value in [
        'Respiratory protection', 'Atemschutz']),
}


def wrapper_heading(theme, field, heading):
    """Only finite topic wrappers; qualifiers and wrong section numbers survive."""
    number, roots = ROOT_HEADINGS[theme]
    raw = str(heading).strip()
    numbered = re.match(r'^(?:(?:SECTION|ABSCHNITT)\s+)?(\d+)(?:\.\d+)*(?:[.:\s-]+)(.*)$', raw, re.I)
    if numbered and int(numbered[1]) != number:
        return False
    named = re.fullmatch(r'(?:SECTION|ABSCHNITT)\s+\d+\s*[:.\-]?\s*(.+)', raw, re.I)
    key = heading_key(named[1] if named else heading)
    if key in {heading_key(value) for value in roots}:
        return True
    if key in GENERIC or key == heading_key(field):
        return True
    if theme == 'World_Personal_Protection_Measures':
        return key in PPE_PARENTS or key in PPE_FIELD_HEADINGS.get(field, ())
    return False


def narrative_rows(field, raw, theme):
    result = []
    for item in raw if isinstance(raw, list) else [raw]:
        row = deepcopy(item) if isinstance(item, dict) else {'Text': item}
        # Some frozen GT rows already contain Context materialized by the old
        # projector. Apply exactly the same finite rule to both representations.
        if 'Context' in row:
            remaining = [value for value in values(row['Context'])
                         if not wrapper_heading(theme, field, value)]
            if not remaining:
                del row['Context']
            elif len(remaining) != len(values(row['Context'])):
                row['Context'] = remaining
        headings = [value for value in values(row.get('Source_Headings', []))
                    if not wrapper_heading(theme, field, value)]
        derived = legacy.derived_context(theme, field, headings)
        for name, value in derived.items():
            if name not in row:
                row[name] = value
            elif [norm_text(text(v)) for v in values(row[name])] != [norm_text(text(v)) for v in values(value)]:
                conflict = name + ': ' + text(value)
                if conflict not in row.setdefault('Context_Conflict', []):
                    row['Context_Conflict'].append(conflict)
        # The fixed field already owns this route. Remove only an exactly
        # agreeing duplicate; wrong routes and heading conflicts remain errors.
        implicit = legacy.FIELD_ROUTE.get(field) if theme == 'World_First_Aid_Measures' else None
        if implicit and row.get('Exposure_Route') == implicit and not row.get('Context_Conflict'):
            del row['Exposure_Route']
        result.append(row)
    return result


def storage_code(value):
    if not isinstance(value, str):
        return value
    prefix = r'(?:(?:LGK|Storage class|Lagerklasse)\s*:?\s*)?'
    code = r'(\d+(?:\.\d+)?[A-D]?)'
    for pattern in [prefix + code, prefix + r'\(\s*' + code + r'\s*\)']:
        match = re.fullmatch(pattern, value.strip(), re.I)
        if match:
            return match[1].upper()
    return value


def project(data, theme):
    if theme not in SEVEN or theme == 'World_GHS_Labeling':
        return legacy.project(data, theme)
    if not isinstance(data, dict):
        return legacy.project(data, theme)
    result = deepcopy(data)
    body = result.get(theme)
    if not isinstance(body, dict):
        return result, []
    if theme in NARRATIVE:
        for field, raw in list(body.items()):
            if field in FIELDS[theme]:
                body[field] = narrative_rows(field, raw, theme)
    elif theme == 'DE_TRGS_510_Storage_class' and 'Storage_Class' in body:
        rows = body['Storage_Class']
        for row in rows if isinstance(rows, list) else [rows]:
            if isinstance(row, dict) and 'Code' in row:
                row['Code'] = storage_code(row['Code'])
    return result, []
