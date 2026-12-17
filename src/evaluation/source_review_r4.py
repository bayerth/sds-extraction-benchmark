"""Opt-in R4 source-group scoring; historical policies remain byte-identical."""
from collections import Counter
from copy import deepcopy
import re

from src.evaluation.field_evaluation import Evaluation
from src.evaluation.normalization import content_units, exact_match, is_empty, norm_text
from src.evaluation.record_alignment import align_records
from src.evaluation.source_review_tables_r4 import score_source_tables
from src.evaluation.source_review_facts_r4 import evaluate_fact_based as record_facts

EVALUATION_POLICY = 'record-aligned-source-review-r4-v10'
FACT_POLICY = 'source-review-r4-anchored-facts-v9'
ENUM_LABELS = {'Material number', 'Legacy SDS'}


def _enum(value, kind):
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return sorted(norm_text(item) for item in value)
    if not isinstance(value, str):
        return value
    if kind == 'material':
        items = re.split(r'\s*[,;\n]\s*', value)
        if all(re.fullmatch(r'\d+', item) for item in items):
            return sorted(items)
    if kind == 'lgk':
        items = [item.rstrip('.') for item in re.split(r'\s*[,;\n]\s*', value)]
        if all(re.fullmatch(r'LGK\s+[\dA-Za-z.\-]+', item) for item in items):
            return sorted(norm_text(item) for item in items)
    if kind == 'legacy':
        # Whole number/USE FOR pairs remain indivisible enumeration entries.
        items = re.split(r'\s*[;\n]\s*|,\s*(?=\d+\s*-\s*USE FOR)', value)
        if all(re.search(r'\d+.*USE FOR', item, re.I) for item in items):
            return sorted(norm_text(item) for item in items)
    return value


def canonicalize(document, *, anchor_groups=True):
    """Normalize declared enumerations and anchor source blocks within parents."""
    def walk(value):
        if isinstance(value, list):
            return [walk(item) for item in value]
        if not isinstance(value, dict):
            return value
        group_keys = {'Source_Groups', 'Groups'}
        result = {key: walk(child) for key, child in value.items() if key not in group_keys}
        label = value.get('Label')
        if label == 'Material number' and 'Value' in result:
            result['Value'] = _enum(result['Value'], 'material')
        if label == 'Legacy SDS' and 'Value' in result:
            result['Value'] = _enum(result['Value'], 'legacy')
        if str(value.get('Regulation_or_Inventory', '')).startswith('Joint storage') and 'Status_or_Requirement' in result:
            result['Status_or_Requirement'] = _enum(result['Status_or_Requirement'], 'lgk')
        for group_key in group_keys & value.keys():
            groups = value[group_key]
            if not anchor_groups and isinstance(groups, list):
                result[group_key] = [walk(item) for item in groups]
            elif not isinstance(groups, list):
                result[group_key] = groups
            else:
                occurrences = Counter()
                for index, group in enumerate(groups):
                    label = norm_text(group['Label']) if isinstance(group, dict) and isinstance(group.get('Label'), str) else '@unlabelled'
                    number = occurrences[label]; occurrences[label] += 1
                    # Repeated headings are separate occurrences, bounded by the parent.
                    result[f'{group_key}<{label}>[{number}]'] = walk(group)
        return result
    return walk(deepcopy(document))


def _tables(value):
    return isinstance(value, list) and any(isinstance(item, dict) and 'Columns' in item and 'Rows' in item for item in value)


def _score(prediction, reference):
    result = Evaluation()
    result.counts['evaluated_sections'] = 1
    def visit(pred, ref, path, pp=True, rp=True, ordered=True):
        if _tables(ref) or (_tables(pred) and not rp):
            score_source_tables(result, pred, ref if rp else [], path, path, path, pp, rp, ordered)
        elif isinstance(ref, dict) or isinstance(pred, dict):
            p = pred if isinstance(pred, dict) else {}
            r = ref if isinstance(ref, dict) else {}
            before = len(result.fields)
            for key in sorted(set(p) | set(r)):
                visit(p.get(key), r.get(key), path+'.'+key if path else key, pp and key in p, rp and key in r, ordered)
            if before == len(result.fields):
                result.add(path, pred, ref, pp, rp, forced='FP' if not rp else None)
            if pp and not isinstance(pred, dict) and not is_empty(pred):
                result.add(path+'#invalid', pred, None, True, False, forced='FP')
        elif (isinstance(ref, list) and any(isinstance(row, dict) for row in ref)) or (isinstance(pred, list) and any(isinstance(row, dict) for row in pred)):
            p = pred if isinstance(pred, list) else []
            r = ref if isinstance(ref, list) else []
            pairs, info = align_records([v if isinstance(v,dict) else {'@text':v} for v in p], [v if isinstance(v,dict) else {'@text':v} for v in r], {})
            matched = dict(pairs); used = set(matched.values())
            for i, row in enumerate(r):
                j = matched.get(i); start = len(result.fields)
                visit(p[j] if j is not None else None, row, f'{path}[{i}]', j is not None, True, ordered and i == j)
                complete = j is not None and all(f['outcome'] in ('TP', 'TN') for f in result.fields[start:])
                result.counts['matched_records' if j is not None else 'missing_records'] += 1
                result.counts['complete_records'] += complete
                result.counts['reordered_records'] += j is not None and i != j
                result.records.append(dict(table=path, reference_index=i, prediction_index=j, status='matched' if j is not None else 'missing', complete=complete, **info))
            for j, row in enumerate(p):
                if j not in used:
                    visit(row, None, f'{path}[extra:{j}]', True, False)
                    result.counts['extra_records'] += 1
        else:
            result.add(path, pred, ref, pp, rp, ordered=ordered, forced='FP' if not rp else None)
    visit(prediction, reference, '')
    return result


def evaluate_fields(prediction, reference, schema=None, threshold=1.0, policy=EVALUATION_POLICY):
    if policy != EVALUATION_POLICY or threshold != 1.0:
        raise ValueError('R4 requires its versioned policy and exact threshold 1.0')
    if schema and schema.get('schema_revision') != 'v3-r4':
        raise ValueError('R4 requires schema revision v3-r4')
    result = _score(canonicalize(prediction), canonicalize(reference))
    result.counts['section_exact_matches'] = int(exact_match(canonicalize(prediction, anchor_groups=False), canonicalize(reference, anchor_groups=False)) and all(f['outcome'] in ('TP', 'TN') for f in result.fields))
    return result


def evaluate_fact_based(prediction, reference, policy=FACT_POLICY):
    if policy != FACT_POLICY:
        raise ValueError('R4 requires its versioned fact policy')
    p, g = canonicalize(prediction), canonicalize(reference)
    table_details = []
    def remove_tables(pred, ref, path=''):
        if isinstance(pred, list) or isinstance(ref, list):
            pl = pred if isinstance(pred, list) else []
            rl = ref if isinstance(ref, list) else []
            pairs, _ = align_records([v if isinstance(v, dict) else {'@text': v} for v in pl],
                                     [v if isinstance(v, dict) else {'@text': v} for v in rl], {})
            matched = dict(pairs)
            for i, row in enumerate(rl):
                j = matched.get(i)
                remove_tables(pl[j] if j is not None else None, row, f'{path}[{i}]')
            for j, row in enumerate(pl):
                if j not in matched.values():
                    remove_tables(row, None, f'{path}[extra:{j}]')
            return
        if not isinstance(pred, dict) and not isinstance(ref, dict):
            return
        pd = pred if isinstance(pred, dict) else {}
        rd = ref if isinstance(ref, dict) else {}
        for key in list(set(pd) | set(rd)):
            a, b = pd.get(key), rd.get(key); here = path+'.'+key if path else key
            if _tables(a) or _tables(b):
                scored = _score({key: a} if key in pd else {}, {key: b} if key in rd else {})
                for field in scored.fields:
                    pu = content_units(field['pred']) if field['prediction_field'] is not None else Counter()
                    gu = content_units(field['gt']) if field['reference_field'] is not None else Counter()
                    common = pu & gu
                    for outcome, units in [('TP', common), ('FP', pu-common), ('FN', gu-common)]:
                        for unit, count in units.items():
                            table_details.extend(dict(outcome=outcome, scope=here, reference=unit if outcome!='FP' else None, prediction=unit if outcome!='FN' else None, reference_path=here+field['field'][len(key):] if outcome!='FP' else None, prediction_path=here+field['field'][len(key):] if outcome!='FN' else None, method='source_column_row') for _ in range(count))
                pd.pop(key, None); rd.pop(key, None)
            elif isinstance(a, (dict, list)) or isinstance(b, (dict, list)):
                remove_tables(a, b, here)
    remove_tables(p, g)
    def partition_groups(document):
        parts = {}
        def split(value, path=''):
            if isinstance(value, dict):
                result = {}
                for key, child in value.items():
                    here = path+'.'+key if path else key
                    if key.startswith(('Source_Groups<', 'Groups<')):
                        parts[here] = split(child, here)
                    else:
                        result[key] = split(child, here)
                return result
            if isinstance(value, list):
                return [split(child, f'{path}[{i}]') for i, child in enumerate(value)]
            return value
        parts[''] = split(document)
        return parts
    pp, gp = partition_groups(p), partition_groups(g)
    details = list(table_details)
    for path in sorted(pp.keys() | gp.keys()):
        outside = record_facts(pp.get(path, {}), gp.get(path, {}))
        for item in outside['details']:
            item['source_scope'] = path
            for key in ('reference_path', 'prediction_path'):
                if path and item.get(key):
                    item[key] = path+'.'+item[key]
            details.append(item)
    counts = Counter(item['outcome'] for item in details)
    tp, fp, fn = (counts[k] for k in ('TP', 'FP', 'FN'))
    div = lambda a, b: a/b if b else None
    return dict(fact_based_policy=FACT_POLICY, fact_based_tp=tp, fact_based_fp=fp,
                fact_based_fn=fn, reference_facts=tp+fn, fact_based_precision=div(tp,tp+fp),
                fact_based_recall=div(tp,tp+fn), fact_based_f1=div(2*tp,2*tp+fp+fn), details=details)
