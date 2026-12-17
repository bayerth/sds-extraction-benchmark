"""Version-owned, entity-scoped thematic scoring with a GT-blind legacy adapter."""
from collections import Counter
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from paper_experiments.thematic_r2_r1_20261211 import contract_v2 as c
from src.evaluation.field_evaluation import Evaluation
from src.evaluation.normalization import norm_text, exact_match, content_units
from src.evaluation.record_alignment import assignment

EVALUATION_POLICY = 'thematic-r2-r1-scoped-content-v2'
FACT_POLICY = 'thematic-r2-r1-scoped-facts-v2'
METADATA = {'Status_Text', 'Source_Label', 'Sequence', 'Language', 'Legal_Area'}
TYPE_ALIASES = {'cas-no': 'cas number', 'cas no': 'cas number', 'cas': 'cas number', 'ec-no': 'ec number', 'ec no': 'ec number', 'ec': 'ec number', 'product name': 'product name', 'alternative names': 'alternative name(s)'}


def key(value):
    return norm_text(c.text(value))


def identity(value):
    return key(value).casefold()


def clean(row):
    if not isinstance(row, dict):
        return {'Invalid_Record': row}
    row = c.clean_record(row)
    if 'Value' in row or 'Unit' in row:
        value = row.pop('Value', '')
        unit = row.pop('Unit', '')
        # A combined value+unit and its explicit split are identical only when
        # the same literal pair is retained. No unit or number conversion.
        row['Measurement'] = ' '.join(c.text(v) for v in [value, unit] if v != '')
    for field in ['Method', 'Conditions']:
        if field in row:
            row[field] = sorted({key(c.method_key(v)).casefold() if field == 'Method' else key(c.condition_key(v)) for v in c.values(row[field])})
    return row


def compatible(field, p, r, ps, rs):
    if not isinstance(p, dict) or not isinstance(r, dict):
        return False
    if field in ['Names', 'Numbers']:
        kind = lambda row: TYPE_ALIASES.get(identity(row.get('Type', '')), identity(row.get('Type', '')))
        return bool(kind(r)) and kind(p) == kind(r)
    if field == 'Classification':
        if identity(p.get('Hazard_Class', '')) != identity(r.get('Hazard_Class', '')) or not r.get('Hazard_Class'):
            return False
        peers = [s for s in rs if identity(s.get('Hazard_Class', '')) == identity(r['Hazard_Class'])]
        if len(peers) == 1:
            return True
        code = lambda v: re.findall(r'\bH\d{3}[a-z]*\b', c.text(v.get('Hazard_Statements', '')))
        if code(r) and code(p):
            return code(r) == code(p)
        return all(identity(p.get(k, '')) == identity(r.get(k, '')) for k in ['Hazard_Category', 'Route_of_Exposure', 'Additional_Statement'])
    # Missing material may never borrow a component-specific measurement.
    if any(v.get('Material') for v in rs + ps) and identity(p.get('Material', '')) != identity(r.get('Material', '')):
        return False
    if len(rs) == len(ps) == 1:
        return True
    same = [v for v in rs if identity(v.get('Material', '')) == identity(r.get('Material', ''))]
    for attr in ['Conditions', 'Method', 'Unit']:
        anchor = lambda row: tuple(sorted(identity(c.method_key(v)) if attr == 'Method' else key(c.condition_key(v)) if attr == 'Conditions' else key(v) for v in c.values(row.get(attr))))
        if len({anchor(v) for v in same}) > 1:
            if anchor(p) != anchor(r):
                return False
    return True


def theme_of(reference, schema=None):
    if schema:
        required = schema.get('required', [])
        found = [t for t in c.THEMES if t in required]
        if len(found) == 1:
            return found[0]
    found = [t for t in c.THEMES if isinstance(reference, dict) and t in reference]
    if len(found) != 1:
        raise ValueError('A single thematic reference is required')
    return found[0]


def counters(prediction, reference, theme):
    prediction, pissues = c.project(prediction, theme)
    reference, rissues = c.project(reference, theme)
    pcount, rcount, records = Counter(), Counter(), []

    def add(target, path, value):
        if isinstance(value, dict):
            for k, v in value.items():
                if k not in METADATA:
                    add(target, path + '/' + k, v)
        elif isinstance(value, list):
            for v in value:
                add(target, path, v)
        elif value is not None and value != '':
            target[path, key(c.framework_key(value) if path.endswith('/Regulatory_Framework') else value)] += 1

    def row_counts(value, field):
        counts = Counter()
        add(counts, '', value if field == 'Classification' else clean(value))
        return counts

    def visit(p, r, path):
        field = path.rsplit('/', 1)[-1]
        if field in ['Names', 'Numbers'] and (isinstance(r, list) or isinstance(p, list)):
            for value, target in [(p, pcount), (r, rcount)]:
                for row in c.values(value):
                    if not isinstance(row, dict):
                        add(target, path + '/invalid', row)
                        continue
                    kind = TYPE_ALIASES.get(identity(row.get('Type', '')), identity(row.get('Type', '')))
                    name = 'Name' if field == 'Names' else 'Number'
                    add(target, path + '/' + (kind or '<missing role>'), row.get(name))
                    for attr, item in row.items():
                        if attr not in METADATA | {'Type', name}:
                            add(target, path + '/unexpected/' + attr, item)
            return
        if isinstance(r, list) and any(isinstance(v, dict) for v in r) or isinstance(p, list) and any(isinstance(v, dict) for v in p):
            ps, rs = p if isinstance(p, list) else [], r if isinstance(r, list) else []
            # Maximize retained scoped content among eligible one-to-one pairs.
            # A constant tie weight incorrectly penalized reordered same-owner rows.
            scale = len(ps) + len(rs) + 1
            weights = [[1 + scale * sum((row_counts(pv, field) & row_counts(rv, field)).values())
                        if compatible(field, pv, rv, ps, rs) else -10000 for pv in ps] + [0] * len(rs) for rv in rs]
            pairs = {i: j for i, j in assignment(weights) if j < len(ps) and weights[i][j] > 0} if rs else {}
            used = set(pairs.values())
            for i, rv in enumerate(rs):
                j = pairs.get(i)
                pv = ps[j] if j is not None else {}
                path_i = path + '/' + str(i)
                if field in ['Classification', 'Names', 'Numbers']:
                    pc, rc = pv, rv
                else:
                    pc, rc = clean(pv), clean(rv)
                add(pcount, path_i, pc)
                add(rcount, path_i, rc)
                records.append(dict(table=path, reference_index=i, prediction_index=j, status='matched' if j is not None else 'missing', complete=j is not None and pc == rc))
            for j, pv in enumerate(ps):
                if j not in used:
                    add(pcount, path + '/extra:' + str(j), pv if field == 'Classification' else clean(pv))
                    records.append(dict(table=path, reference_index=None, prediction_index=j, status='extra', complete=False))
            if not isinstance(p, list) and p is not None:
                add(pcount, path + '/invalid_type', p)
        elif isinstance(r, dict) or isinstance(p, dict):
            pd, rd = p if isinstance(p, dict) else {}, r if isinstance(r, dict) else {}
            for name in sorted(set(pd) | set(rd)):
                if name not in METADATA:
                    visit(pd.get(name), rd.get(name), path + '/' + name)
            if p is not None and not isinstance(p, dict):
                add(pcount, path + '/invalid_type', p)
        else:
            add(pcount, path, p)
            add(rcount, path, r)

    visit(prediction, reference, '')
    return pcount, rcount, records, prediction, reference, pissues + rissues


def evaluate_fields(prediction, reference, schema=None, threshold=1.0, policy=EVALUATION_POLICY):
    if policy != EVALUATION_POLICY or threshold != 1.0:
        raise ValueError('Select the explicit thematic R2-r1 exact policy')
    p, r, records, pd, rd, issues = counters(prediction, reference, theme_of(reference, schema))
    common = p & r
    result = Evaluation()
    for outcome, counts in [('TP', common), ('FP', p - common), ('FN', r - common)]:
        for (path, value), count in sorted(counts.items()):
            for n in range(count):
                result.add(path + '[' + str(n) + ']', value if outcome != 'FN' else None, value if outcome != 'FP' else None, outcome != 'FN', outcome != 'FP', forced=outcome, prediction_field=path, reference_field=path)
    result.records = records
    for row in records:
        result.counts[{'matched': 'matched_records', 'missing': 'missing_records', 'extra': 'extra_records'}[row['status']]] += 1
        result.counts['complete_records'] += row['complete']
    result.counts.update(evaluated_sections=1, section_exact_matches=int(exact_match(pd, rd)), reordered_records=sum(v['status'] == 'matched' and v['reference_index'] != v['prediction_index'] for v in records))
    return result


def evaluate_fact_based(prediction, reference, policy=FACT_POLICY):
    if policy != FACT_POLICY:
        raise ValueError('Select the thematic R2-r1 fact policy')
    p, r, *_ = counters(prediction, reference, theme_of(reference))
    def split(counts):
        result = Counter()
        for (path, value), n in counts.items():
            for unit, multiplicity in content_units(value).items():
                result[path, unit] += n * multiplicity
        return result
    p, r = split(p), split(r)
    common = p & r
    details = []
    for outcome, counts in [('TP', common), ('FP', p - common), ('FN', r - common)]:
        for (path, value), n in sorted(counts.items()):
            details.extend(dict(outcome=outcome, reference=value if outcome != 'FP' else None, prediction=value if outcome != 'FN' else None, reference_path=path if outcome != 'FP' else None, prediction_path=path if outcome != 'FN' else None, method='thematic_r2_r1_scoped') for _ in range(n))
    counts = Counter(d['outcome'] for d in details)
    tp, fp, fn = (counts[k] for k in ['TP', 'FP', 'FN'])
    div = lambda a, b: a / b if b else None
    return dict(fact_based_policy=FACT_POLICY, fact_based_tp=tp, fact_based_fp=fp, fact_based_fn=fn, reference_facts=tp + fn, fact_based_precision=div(tp, tp + fp), fact_based_recall=div(tp, tp + fn), fact_based_f1=div(2 * tp, 2 * tp + fp + fn), details=details)
