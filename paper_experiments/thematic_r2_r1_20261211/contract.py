"""Bounded, reference-independent corrections to the frozen thematic R2 contract."""
from copy import deepcopy
import re

from paper_experiments.thematic_r2_r1_20261211 import legacy_contract as legacy
from src.evaluation.normalization import norm_text

ROOT, OLD, THEMES = legacy.ROOT, legacy.OLD, legacy.THEMES
REVISION = 'thematic-r2-r1-20261211'
FIELDS = legacy.FIELDS + ['Source']
# This is the private adapter copy, never the historical release module.
legacy.FIELDS = FIELDS
values, text, append = legacy.values, legacy.text, legacy.append
property_catalog = legacy.property_catalog
clean_record = legacy.clean_record


def label(value):
    return re.sub(r'[^a-z0-9]+', ' ', str(value).casefold()).strip()


# Only finite role synonyms. In particular, product and SDS numbers stay separate.
ROLE_LABELS = {
    'Names': {
        'Product_Name': ['product name', 'product identifier', 'ghs product identifier', 'identification of the substance', 'trade name or designation', 'produktname', 'produktidentifikator', 'produkt'],
        'Alternative_Name': ['alternative name', 'alternative names', 'alternative name(s)', 'other means of identification', 'alias'],
    },
    'Numbers': {
        'Article_Number': ['article number'],
        'Product_Number': ['product number', 'product code', 'product code(s)', 'code'],
        'Other_Product_Number': ['other identifying product number', 'other identifying product numbers'],
        'SDS_Number': ['sds number', 'safety data sheet number', 'sds id', 'sds id number', 'sds reference number', 'document number', 'document id', 'document reference number', 'reference number', 'sdb nr', 'id nr'],
        'Version': ['version', 'sds version', 'safety data sheet version'],
        'CAS_Number': ['cas', 'cas no', 'cas number'],
        'EC_Number': ['ec', 'ec no', 'ec number'],
        'REACH_Registration_Number': ['registration number (reach)', 'reach registration number', 'reach registration no'],
        'CLP_Index_Number': ['index number in clp annex vi', 'clp annex vi index number', 'clp index number'],
        'UN_Number': ['un number', 'un/id no', 'un/id number', 'un number or id number', 'un nummer oder id nummer'],
        'UFI': ['ufi'],
    },
}
ROLE_ALIASES = {collection: {label(alias): role for role, aliases in roles.items() for alias in [role, *aliases]}
                for collection, roles in ROLE_LABELS.items()}


def identifier_role(value, collection, source_label=None):
    """Use a caption only for an unrecognized type; never override a known conflict."""
    mapped = ROLE_ALIASES[collection].get(label(value))
    if mapped:
        return mapped
    # A missing type is still an error, even if a caption happens to be present.
    if value and source_label and label(value) in {'identifier', 'number', 'name'}:
        return ROLE_ALIASES[collection].get(label(source_label), value)
    return value


NUMBER = r'(?:ca\.\s*|approximately\s+|approx\.\s*)?' + legacy.NUMBER
UNIT = r'(?:g/cm[³3]|kg/m[³3]|(?:m|µ|μ|n)?g/(?:kg|[lL])|(?:m|c)m[²2]/s|(?:m|h|k)?Pa(?:[.· ]s)?|bar(?:\(a\))?|mm Hg|lbs/gal|cSt|cP|g/mol|°[CF]|º[CF]|vol\s*%|%)'
NUMERIC = re.compile(r'\s*' + NUMBER + r'\s*', re.I)
MEASUREMENT = re.compile(r'\s*(' + NUMBER + r')\s*(' + UNIT + r')(?:\s+(.+))?\s*')
TEMPERATURE = r'(?:at\s+|bei\s+|@\s*)?' + legacy.NUMBER + r'\s*[°º][CF]'
CONDITION = re.compile(r'\s*(?:' + TEMPERATURE + r'|(?:air|water)\s*=\s*1)\s*', re.I)
SOURCE = re.compile(r'\s*\(?(ECHA Chem)\)?\s*', re.I)
SOURCE_TAIL = re.compile(r'\s*\((ECHA Chem)\)\s*$', re.I)
METHOD = re.compile(r'\s*\(?((?:ASTM|DIN|EN|ISO)\s+[A-Z0-9][A-Z0-9 .:/-]*|closed cup|open cup|c\.c\.|o\.c\.)\)?\s*', re.I)
TEXT_VALUES = {'Physical_State', 'Color', 'Odor', 'Form'}


def condition_key(value):
    """Remove a measurement-condition introducer, never a numeral or unit."""
    return re.sub(r'^\s*(?:at\s+|bei\s+|@\s*)', '', value, flags=re.I).strip() if isinstance(value, str) else value


def method_key(value):
    return {'c.c.': 'closed cup', 'c.c': 'closed cup', 'o.c.': 'open cup', 'o.c': 'open cup'}.get(str(value).strip().casefold(), value)


def qualifier(row, value):
    """Move only a fully recognized qualifier; keep all other wording intact."""
    if not isinstance(value, str):
        return False
    source = SOURCE.fullmatch(value)
    method = METHOD.fullmatch(value)
    if source:
        append(row, 'Source', source[1])
    elif CONDITION.fullmatch(value):
        append(row, 'Conditions', value.strip())
    elif method:
        append(row, 'Method', method[1])
    else:
        return False
    return True


def canonical_record(field, original):
    if not isinstance(original, dict):
        return original
    row = deepcopy(original)
    # Preserve condition wording and citation roles before measuring lexical equality.
    for name in ['Value', 'Assessment', 'Other_Information']:
        remaining = []
        for value in values(row.pop(name, None)):
            if name != 'Value' and qualifier(row, value):
                continue
            if isinstance(value, str) and name == 'Value':
                citation = SOURCE_TAIL.search(value)
                if citation:
                    append(row, 'Source', citation[1])
                    value = value[:citation.start()].rstrip()
            remaining.append(value)
        if remaining:
            row[name] = remaining[0] if len(remaining) == 1 else remaining
    value = row.get('Value')
    if isinstance(value, str):
        match = MEASUREMENT.fullmatch(value) if not row.get('Unit') else None
        if match and (not match[3] or CONDITION.fullmatch(match[3]) or SOURCE.fullmatch(match[3]) or METHOD.fullmatch(match[3])):
            row['Value'], row['Unit'] = match[1].strip(), match[2].strip()
            if match[3]:
                qualifier(row, match[3])
        elif not row.get('Unit'):
            # A dimensionless result and its explicit reference basis.
            reference = re.fullmatch(r'\s*(' + NUMBER + r')\s*\(((?:air|water)\s*=\s*1)\)\s*', value, re.I)
            if reference:
                row['Value'] = reference[1].strip()
                append(row, 'Conditions', reference[2])
            elif field not in TEXT_VALUES and not NUMERIC.fullmatch(value):
                row.pop('Value')
                append(row, 'Assessment', value)
    if field == 'pH' and not row.get('Value') and isinstance(row.get('Assessment'), str) and NUMERIC.fullmatch(row['Assessment']):
        row['Value'] = row.pop('Assessment')
    return row


def group_assessments(rows):
    """Coalesce only context-free qualitative assertions within identical material."""
    result, groups = [], {}
    for row in rows:
        if isinstance(row, dict) and 'Assessment' in row and set(row) <= {'Assessment', 'Material'}:
            material = text(row.get('Material'))
            if material in groups:
                append(groups[material], 'Assessment', row['Assessment'])
            else:
                result.append(deepcopy(row))
                groups[material] = result[-1]
        else:
            result.append(deepcopy(row))
    return result


def group_identical_measurements(rows):
    """Join complementary annotations only on an identical, unambiguous result."""
    buckets = {}
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get('Value'), str) or not isinstance(row.get('Unit'), str):
            continue
        if not set(row) <= {'Value', 'Unit', 'Conditions', 'Material', 'Method', 'Source'}:
            continue
        anchor = (norm_text(row['Value']), norm_text(row['Unit']), text(row.get('Material')),
                  tuple(sorted(norm_text(condition_key(v)) for v in values(row.get('Conditions')))))
        buckets.setdefault(anchor, []).append(index)
    removed = set()
    result = deepcopy(rows)
    for indices in buckets.values():
        signatures = {tuple(sorted(norm_text(method_key(v)).casefold() for v in values(rows[i].get('Method')))) for i in indices if rows[i].get('Method')}
        if len(signatures) > 1:
            continue
        first = result[indices[0]]
        for index in indices[1:]:
            for name in ['Method', 'Source']:
                for value in values(rows[index].get(name)):
                    normalize = lambda item: norm_text(method_key(item)).casefold() if name == 'Method' else norm_text(item)
                    if normalize(value) not in [normalize(item) for item in values(first.get(name))]:
                        append(first, name, value)
            removed.add(index)
    return [row for index, row in enumerate(result) if index not in removed]


def ate_records(rows):
    result = []
    for original in rows:
        row = canonical_record('ATE', original)
        if not isinstance(row, dict):
            result.append(row)
            continue
        other = row.get('Other_Information')
        match = re.fullmatch(r'ATEmix\s*\(inhalation-(dust/mist|vapor|gas)\)', other, re.I) if isinstance(other, str) else None
        if match and not row.get('Conditions'):
            row['Conditions'] = match[1].lower()
            row.pop('Other_Information')
        # A pooled availability assertion can be expanded into its explicitly
        # listed atmospheres. Numeric measurements may never be distributed.
        conditions = row.get('Conditions')
        parts = [v.strip() for v in conditions.split(';')] if isinstance(conditions, str) else []
        if row.get('Status') and set(row) <= {'Status', 'Status_Text', 'Conditions', 'Material'} and len(parts) > 1 and all(v in ['dust/mist', 'vapor', 'gas'] for v in parts):
            result.extend({**row, 'Conditions': value} for value in parts)
        else:
            result.append(row)
    return result


def property_records(field, value):
    return group_identical_measurements(group_assessments([canonical_record(field, row) for row in legacy.property_records(field, value)]))


POSITIVE = re.compile(r'^This (?:chemical|material) is considered hazardous by (.+?)[.]?$', re.I)


def framework_key(value):
    """Finite legal-reference wrappers, without inferring an unprinted jurisdiction."""
    if not isinstance(value, str):
        return value
    item = value.strip().rstrip('.:')
    clp = r'(?:(?:Classification according to|Entsprechend der)\s+)?(?:Regulation\s*\(EC\)\s*No\.?|Verordnung\s*\(EG\)\s*Nr\.?)\s*1272/2008\s*[\[(]CLP[\])]'
    if re.fullmatch(clp, item, re.I) or re.fullmatch(r'Einstufung\s*\(CLP\)', item, re.I):
        return 'EU_CLP_1272/2008'
    osha = r'(?:(?:GHS classification in accordance with|Classified According to)\s+)?(?:the\s+)?(?:2012\s+)?OSHA\s+(?:Hazard Communication Standard|HCS)(?:\s+2012)?(?:\s*\((?:29\s+CFR\s+1910[.]1200|HCS)\))?'
    if re.fullmatch(osha, item, re.I):
        return 'OSHA_HCS'
    return value


def project(data, theme):
    result, issues = legacy.project(data, theme)
    result = deepcopy(result)
    if theme == 'Identifiers':
        root = result.get(theme)
        if isinstance(root, dict):
            for collection in ROLE_LABELS:
                for row in root.get(collection, []) if isinstance(root.get(collection, []), list) else []:
                    if isinstance(row, dict) and 'Type' in row:
                        row['Type'] = identifier_role(row['Type'], collection, row.get('Source_Label'))
    elif theme in ['Physical_Chemical_Properties', 'Safety_Related_Properties']:
        for group, body in result.get(theme, {}).items():
            if isinstance(body, dict):
                for field, rows in body.items():
                    if isinstance(rows, list):
                        body[field] = group_identical_measurements(group_assessments([canonical_record(field, row) for row in rows]))
    else:
        root = result.get(theme, {})
        if isinstance(root, dict):
            frameworks = []
            for statement in values(root.get('Regulatory_Framework')):
                positive = POSITIVE.fullmatch(statement) if isinstance(statement, str) else None
                if positive:
                    root.setdefault('Product_Verdict', [])
                    if norm_text(statement) not in [norm_text(value) for value in values(root['Product_Verdict'])]:
                        append(root, 'Product_Verdict', statement)
                    frameworks.append(positive[1])
                else:
                    frameworks.append(statement)
            if 'Regulatory_Framework' in root:
                # Preserve source wording here. Framework wrappers are normalized only when scoring.
                root['Regulatory_Framework'] = frameworks
            for row in root.get('Classification', []):
                if isinstance(row, dict) and 'Hazard_Statements' in row:
                    original = row['Hazard_Statements']
                    transformed = [re.sub(r'^(H\d{3}[a-z]*)\s*[-:–]\s*', r'\1 ', value) if isinstance(value, str) else value for value in values(original)]
                    row['Hazard_Statements'] = transformed if isinstance(original, list) else transformed[0] if transformed else original
        ate = result.get('Acute_Toxicity_Estimation', {})
        if isinstance(ate, dict):
            for route, rows in ate.items():
                if isinstance(rows, list):
                    ate[route] = ate_records(rows)
    return result, issues
