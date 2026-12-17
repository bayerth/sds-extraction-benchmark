"""GT-blind, conservative migration of thematic records and their source scope."""
from copy import deepcopy
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'paper_experiments/thematic_v31_paper_low_20261209/inputs'
REVISION = 'thematic-r2-20261210'
THEMES = ['World_GHS_Classification', 'Physical_Chemical_Properties', 'Safety_Related_Properties', 'Identifiers']
FIELDS = ['Value', 'Unit', 'Method', 'Conditions', 'Material', 'Assessment', 'Status', 'Status_Text', 'Other_Information']
NUMBER = r'[<>≤≥~≈]?\s*[-+]?\d+(?:[.,]\d+)?(?:\s*[-–]\s*[-+]?\d+(?:[.,]\d+)?)?'
UNIT = r'(?:°[CF]|º[CF]|(?:m|µ|μ|n)?g/(?:kg|[lL]|cm[³3])|(?:m|c)m[²2]/s|(?:m|h|k)?Pa(?:[.· ]s)?|bar(?:\(a\))?|mm Hg|lbs/gal|cSt|cP|g/mol|vol\s*%|%)'
NEGATIVE = re.compile(r'not (?:a hazardous|categorized as hazardous|classified as hazardous)|nicht einstufungspflichtig|nicht als gefährlich|not classified as a hazardous', re.I)


def values(value):
    if isinstance(value, list):
        return [s for child in value for s in values(child)]
    return [] if value is None or value == '' or value == {} else [value]


def text(value):
    return str(value) if isinstance(value, (str, int, float, bool)) else json.dumps(value, sort_keys=True, ensure_ascii=False)


def status(value):
    if not isinstance(value, str):
        return None
    s = value.strip().rstrip('.').casefold()
    if s in ['no data', 'no data available', 'no information available', 'not available', 'data not available', 'keine daten verfügbar', 'keine daten vorhanden', 'keine daten verfügbar.', 'nicht verfügbar']:
        return 'no_data'
    if s in ['not determined', 'nicht bestimmt', 'nicht ermittelt']:
        return 'not_determined'
    if s in ['not applicable', 'nicht anwendbar', 'n/a']:
        return 'not_applicable'
    return None


def property_catalog(theme):
    shape = json.loads((OLD / 'schemas' / (theme + '.json')).read_text())['properties'][theme]['properties']
    return {group: list(body.get('properties', {})) for group, body in shape.items() if isinstance(body, dict) and 'properties' in body}


def append(row, name, value):
    if not values(value):
        return
    if name not in row:
        row[name] = deepcopy(value)
    else:
        row[name] = values(row[name]) + values(value)


def literal_record(value):
    state = status(value)
    if state:
        return {'Status': state, 'Status_Text': value}
    if isinstance(value, str):
        if re.fullmatch(r'\s*' + NUMBER + r'\s*°[CF]\s*[/;(]\s*' + NUMBER + r'\s*°[CF]\)?\s*', value):
            return {'Value': value}
        match = re.fullmatch(r'\s*(' + NUMBER + r')\s*(' + UNIT + r')(?:\s+(.*))?\s*', value)
        if match:
            row = {'Value': match[1].strip(), 'Unit': match[2].strip()}
            if match[3]:
                row['Other_Information'] = match[3].strip()
            return row
    return {'Value': value}


def clean_record(row):
    row = {k: v for k, v in deepcopy(row).items() if values(v)}
    if isinstance(row.get('Value'), str) and not row.get('Unit'):
        parsed = literal_record(row['Value'])
        if 'Unit' in parsed or 'Status' in parsed:
            row.pop('Value')
            for name, value in parsed.items():
                append(row, name, value)
    return row


def thermal_records(row):
    """Split only two explicitly printed C/F values, never convert a temperature."""
    value, unit = row.get('Value'), row.get('Unit')
    if not isinstance(value, str):
        return [row]
    pair = re.fullmatch(r'\s*(' + NUMBER + r')\s*\((' + NUMBER + r')\)\s*', value)
    units = re.fullmatch(r'\s*(°[CF])\s*\((°[CF])\)\s*', unit or '')
    if pair and units:
        return [{**row, 'Value': pair[i], 'Unit': units[i]} for i in [1, 2]]
    pair = re.fullmatch(r'\s*(' + NUMBER + r')\s*/\s*(' + NUMBER + r')\s*', value)
    units = re.fullmatch(r'\s*(°[CF])\s*/\s*(°[CF])\s*', unit or '')
    if pair and units:
        return [{**row, 'Value': pair[i], 'Unit': units[i]} for i in [1, 2]]
    pair = re.fullmatch(r'\s*(' + NUMBER + r')\s*(°[CF])\s*[/;(]\s*(' + NUMBER + r')\s*(°[CF])\)?\s*', value)
    if pair and not unit:
        return [{**row, 'Value': pair[1], 'Unit': pair[2]}, {**row, 'Value': pair[3], 'Unit': pair[4]}]
    return [row]


def record_from_legacy(field, value):
    if not isinstance(value, dict):
        return literal_record(value)
    row = {}
    for name, child in value.items():
        if not values(child):
            continue
        if name in ['Not_Applicable', 'Not_applicable', 'No_Data_Available']:
            if child is True:
                append(row, 'Status', 'no_data' if name == 'No_Data_Available' else 'not_applicable')
            else:
                append(row, 'Other_Information', 'Unsupported flag ' + name + '=' + text(child))
        elif name in ['Value', 'Lower_Limit_Value', 'Upper_Limit_Value', 'Temperature', 'Heat_Value', 'Energy', 'Molar_Mass', 'Color', 'Odor', 'Odor_Threshold', 'Particle_Size', 'Density_at_Temperature', 'Relative_Density_at_Temperature', 'Bulk_Density', 'Relative_Vapor_Density', 'Solubility_Quantity', 'Measured_pH_at_20C', 'Rate_mm_per_s', 'Dust_Explosion_Class']:
            append(row, 'Value', child)
            if name == 'Measured_pH_at_20C':
                append(row, 'Conditions', '20 °C')
        elif name in ['Closed_Cup', 'Open_Cup']:
            append(row, 'Value', child)
            # The measurement branch explicitly asserts the cup type.
            append(row, 'Method', name.replace('_', ' ').lower())
        elif name in ['Closed_Cup_Unit', 'Open_Cup_Unit', 'Temperature_Unit', 'Unit'] or name == 'Type' and field in ['Lower_Explosion_Limit', 'Upper_Explosion_Limit']:
            append(row, 'Unit', child)
        elif name in ['Method', 'Method_for_Closed_Cup', 'Method_for_Open_Cup', 'Measurement_Method', 'Measurement_Technique']:
            append(row, 'Method', child)
        elif name in ['Other_Temperature', 'Conditions', 'Concentration', 'Relative_Concentration', 'Test_Atmosphere']:
            append(row, 'Conditions', child)
        elif name in ['Material', 'Assessment', 'Status', 'Status_Text', 'Other_Information']:
            append(row, name, child)
        elif name.startswith(('Physical_State_at_', 'Form_at_')):
            append(row, 'Value', child)
            append(row, 'Conditions', name.split('_at_', 1)[1].replace('_', ' '))
        elif name == 'Notes' and field in ['Physical_State', 'Form']:
            append(row, 'Value', child)
        elif name in ['Assessment', 'Notes', 'Additional_Statement', 'Check']:
            append(row, 'Assessment', child)
        else:
            append(row, 'Other_Information', name + ': ' + text(child))
    # A pure explicit availability string and a true flag represent the same assertion.
    for name in ['Value', 'Assessment']:
        if isinstance(row.get(name), str) and status(row[name]):
            state = status(row[name])
            append(row, 'Status_Text', row.pop(name))
            if state not in values(row.get('Status')):
                append(row, 'Status', state)
    return row


def property_records(field, value):
    if isinstance(value, list) and all(isinstance(v, dict) and set(v) <= set(FIELDS) for v in value):
        return [clean_record(r) for r in value]
    if isinstance(value, dict) and 'Viscosity_Values' in value:
        rest = {k: v for k, v in value.items() if k != 'Viscosity_Values'}
        return [record_from_legacy(field, {'Value': v, **rest}) for v in values(value['Viscosity_Values'])] or [record_from_legacy(field, rest)]
    rows = [record_from_legacy(field, v) for v in values(value)]
    expanded = []
    for row in rows:
        assessment = row.get('Assessment')
        if not row.get('Value') and isinstance(assessment, str):
            match = re.fullmatch(r'\s*(Closed cup|Open cup)\s*:\s*(.+)', assessment, re.I)
            if match:
                row.pop('Assessment')
                row['Value'] = match[2]
                append(row, 'Method', match[1].lower())
            elif re.match(r'^\s*' + NUMBER + r'\s*°[CF]', assessment):
                row['Value'] = row.pop('Assessment')
        raw = row.get('Value')
        # Source-labeled component clauses can be separated without a GT lookup.
        if isinstance(raw, str) and re.fullmatch(r'[^:;]{1,40}:\s*[^;]+(?:;\s*[^:;]{1,40}:\s*[^;]+)+', raw):
            for segment in raw.split(';'):
                label, body = segment.split(':', 1)
                expanded.append({**row, **literal_record(body.strip()), 'Material': label.strip()})
        else:
            expanded.extend(thermal_records(row))
    return [clean_record(r) for r in expanded]


def category(value):
    return re.sub(r'^(?:category|kategorie)\s*', '', value, flags=re.I).strip() if isinstance(value, str) else value


def classification(row):
    if not isinstance(row, dict):
        return {'Invalid_Record': row}
    row = deepcopy(row)
    if 'Hazard_Category' in row:
        row['Hazard_Category'] = category(row['Hazard_Category'])
    hazard = row.get('Hazard_Class')
    if isinstance(hazard, str):
        match = re.fullmatch(r'(.*?)\s*[,(/-]\s*(oral|dermal|inhalation)\)?\s*', hazard, re.I)
        if match and not row.get('Route_of_Exposure'):
            row['Hazard_Class'] = match[1].strip()
            row['Route_of_Exposure'] = match[2].lower()
    return row


def project(data, theme):
    """Return canonical data and a trace; never access a target reference."""
    if not isinstance(data, dict):
        return {'Unmapped': {'Invalid_Document': data}}, ['Non-object answer']
    result, issues = {}, []
    if theme in ['Physical_Chemical_Properties', 'Safety_Related_Properties']:
        source = data.get(theme, {})
        root = {}
        catalog = property_catalog(theme)
        if not isinstance(source, dict):
            result['Unmapped'] = {theme: source}
        else:
            for group, value in source.items():
                if group in catalog and isinstance(value, dict):
                    root[group] = {field: property_records(field, child) for field, child in value.items() if values(child)}
                elif group == 'Attachments':
                    root[group] = deepcopy(value)
                else:
                    result.setdefault('Unmapped', {})[group] = value
                    issues.append('Unknown/malformed thematic group: ' + group)
        result[theme] = root
        for name, child in data.items():
            if name != theme:
                result.setdefault('Unmapped', {})[name] = child
    elif theme == 'World_GHS_Classification':
        root = data.get(theme, {})
        root = root if isinstance(root, dict) else {'Invalid_Root': root}
        target = {k: deepcopy(v) for k, v in root.items() if k not in ['Hazardous_Definition', 'Classification']}
        for statement in values(root.get('Hazardous_Definition')):
            field = 'Product_Verdict' if isinstance(statement, str) and NEGATIVE.search(statement) else 'Regulatory_Framework'
            append(target, field, statement)
        target['Classification'] = []
        for row in values(root.get('Classification')):
            if isinstance(row, dict) and not row.get('Hazard_Class'):
                verdict = row.get('Additional_Statement')
                if isinstance(verdict, str) and NEGATIVE.search(verdict) and set(row) <= {'Additional_Statement'}:
                    append(target, 'Product_Verdict', verdict)
                    continue
            target['Classification'].append(classification(row))
        result[theme] = target
        for field in ['Regulatory_Framework', 'Product_Verdict']:
            if field in target:
                target[field] = values(target[field])
        for name, child in data.items():
            if name == theme:
                continue
            if name == 'Acute_Toxicity_Estimation' and isinstance(child, dict):
                result[name] = {route: property_records('ATE', r) for route, r in child.items()}
            else:
                result[name] = deepcopy(child)
    else:
        result = deepcopy(data)
    return result, issues
