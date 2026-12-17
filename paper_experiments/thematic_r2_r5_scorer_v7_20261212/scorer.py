"""Scoped R2 content/fact evaluation, preserving the existing four-theme engine."""
from collections import Counter, defaultdict
import json
import re

from paper_experiments.thematic_r2_r1_20261211 import scorer_v2 as parent
from paper_experiments.thematic_r2_r5_scorer_v7_20261212 import contract as c
from src.evaluation.field_evaluation import Evaluation
from src.evaluation.normalization import norm_text, exact_match, content_units, sentence_units

EVALUATION_POLICY = 'thematic-r2-r5-scoped-content-v7'
FACT_POLICY = 'thematic-r2-r5-scoped-facts-v7'


def theme_of(reference, schema=None):
    keys = (schema or {}).get('required', []) or (reference.keys() if isinstance(reference, dict) else [])
    found = [name for name in c.THEMES if name in keys]
    if len(found) != 1:
        raise ValueError('A single known thematic root is required')
    return found[0]


def key(value):
    return norm_text(c.text(value))


def framework_key(value):
    if not isinstance(value, str):
        return value
    if norm_text(value).casefold() == 'clp':
        return 'EU_CLP_1272/2008'
    value = re.sub(r'^Labelling according to ', 'Classification according to ', value)
    value = re.sub(r'^(?:Kennzeichnungselemente|Label elements)\s*\(CLP\)[:.]?$', 'Einstufung (CLP)', value)
    return c.parent.framework_key(value)


storage_code = c.storage_code

def counter(data, theme):
    projected, issues = c.project(data, theme)
    result = Counter()
    groups = defaultdict(Counter)

    def add(path, value, group=None):
        if isinstance(value, dict):
            for name, child in value.items():
                add(path + '/' + name, child, group)
        elif isinstance(value, list):
            for child in value:
                add(path, child, group)
        elif value is not None and value != '':
            result[path, key(value)] += 1
            if group:
                groups[group][path, key(value)] += 1

    for root, body in projected.items():
        if root != theme or not isinstance(body, dict):
            add('/unexpected/' + root, body)
            continue
        for field, raw in body.items():
            path = '/' + theme + '/' + field
            if theme in c.NARRATIVE and field in c.FIELDS[theme]:
                for row in raw:
                    anchor = c.owner(row)
                    group = (path, anchor)
                    add(path + '/scope=' + anchor + '/Text', row.get('Text'), group)
                    for attr, item in row.items():
                        if attr not in {'Text', 'Source_Headings', *c.OWNER_FIELDS}:
                            add(path + '/scope=' + anchor + '/unexpected/' + attr, item, group)
            elif theme == 'World_GHS_Labeling' and field in ['Hazard_Statements', 'Precautionary_Statements']:
                for row in raw:
                    category = key(row.get('Category', ''))
                    code = c.code_key(row.get('Code', ''))
                    text = row.get('Text', '')
                    anchor = 'category=' + category
                    group = (path, anchor + '/code=' + c.text(code))
                    # Code and text form a coupled assertion; a wrong code cannot
                    # borrow the right text from another statement.
                    assertion = ' '.join(c.text(value) for value in [code, text] if value != '')
                    add(path + '/' + anchor + '/Statement', assertion, group)
                    for attr, item in row.items():
                        if attr not in ['Code', 'Text', 'Category', 'Source_Label']:
                            add(path + '/unexpected/' + attr, item, group)
            elif theme == 'World_GHS_Labeling' and field == 'Package_Labeling':
                for row in raw if isinstance(raw, list) else [raw]:
                    if not isinstance(row, dict):
                        add(path + '/invalid', row)
                        continue
                    anchor = c.package_key(row.get('Package', '<missing package>'))
                    group = (path, anchor)
                    # Count the printed limit as an assertion as well as an owner.
                    if 'Package' in row and row['Package'] is not None:
                        add(path + '/' + anchor + '/Package', anchor, group)
                    add(path + '/' + anchor + '/Statements', row.get('Statements'), group)
                    for attr, item in row.items():
                        if attr not in ['Package', 'Statements']:
                            add(path + '/unexpected/' + attr, item, group)
            elif theme == 'DE_TRGS_510_Storage_class' and field == 'Storage_Class':
                for row in raw if isinstance(raw, list) else [raw]:
                    if not isinstance(row, dict):
                        add(path + '/invalid', row)
                        continue
                    code = storage_code(row.get('Code', '<missing code>'))
                    anchor = key(code)
                    group = (path, anchor)
                    if 'Code' in row:
                        add(path + '/' + anchor + '/Code', code, group)
                    add(path + '/' + anchor + '/Description', row.get('Description'), group)
                    for attr, item in row.items():
                        if attr not in ['Code', 'Description', 'Source_Label']:
                            add(path + '/unexpected/' + attr, item, group)
            elif theme == 'World_GHS_Labeling' and field == 'Regulatory_Framework':
                for value in c.values(raw):
                    add(path, framework_key(value))
            else:
                # This also retains unknown fields/default flags as errors.
                add(path, raw)
    return result, groups, projected, issues


def evaluate_fields(prediction, reference, schema=None, threshold=1.0, policy=EVALUATION_POLICY):
    if threshold != 1.0 or policy != EVALUATION_POLICY:
        raise ValueError('Use the explicit complete thematic R2 exact policy')
    theme = theme_of(reference, schema)
    if theme in c.FOUR:
        return parent.evaluate_fields(prediction, reference, schema, threshold, parent.EVALUATION_POLICY)
    p, pg, pd, _ = counter(prediction, theme)
    r, rg, rd, _ = counter(reference, theme)
    result = Evaluation()
    common = p & r
    for outcome, counts in [('TP', common), ('FP', p-common), ('FN', r-common)]:
        for (path, value), n in sorted(counts.items()):
            for i in range(n):
                result.add(path + '[' + str(i) + ']', value if outcome != 'FN' else None,
                           value if outcome != 'FP' else None, outcome != 'FN', outcome != 'FP',
                           forced=outcome, prediction_field=path, reference_field=path)
    pkeys, rkeys = sorted(pg), sorted(rg)
    for i, group in enumerate(rkeys):
        matched = group in pg
        row = dict(table=group[0], scope_key=group[1], reference_index=i,
                   prediction_index=pkeys.index(group) if matched else None,
                   status='matched' if matched else 'missing', complete=matched and pg[group] == rg[group])
        result.records.append(row)
    for j, group in enumerate(pkeys):
        if group not in rg:
            result.records.append(dict(table=group[0], scope_key=group[1], reference_index=None,
                                       prediction_index=j, status='extra', complete=False))
    for row in result.records:
        result.counts[{'matched':'matched_records','missing':'missing_records','extra':'extra_records'}[row['status']]] += 1
        result.counts['complete_records'] += row['complete']
    result.counts.update(evaluated_sections=1, section_exact_matches=int(exact_match(pd, rd)))
    return result


def evaluate_fact_based(prediction, reference, policy=FACT_POLICY):
    if policy != FACT_POLICY:
        raise ValueError('Use the complete thematic R2 fact policy')
    theme = theme_of(reference)
    if theme in c.FOUR:
        result = parent.evaluate_fact_based(prediction, reference)
        return {**result, 'fact_based_policy': FACT_POLICY}
    def facts(data):
        result = Counter()
        for (path, value), n in counter(data, theme)[0].items():
            for unit, multiplicity in content_units(value).items():
                result[path, unit] += n * multiplicity
        return result
    p, r = facts(prediction), facts(reference)

    def streams(data):
        # This is not a projection repair: collect the already scoped text in
        # its existing order. No source/GT file, model or document is consulted.
        projected = c.project(data, theme)[0]
        result = defaultdict(list)
        body = projected.get(theme, {}) if isinstance(projected, dict) else {}
        if theme not in c.NARRATIVE or not isinstance(body, dict):
            return result
        for field, rows in body.items():
            if field not in c.FIELDS[theme]:
                continue
            for row in rows:
                path = '/' + theme + '/' + field + '/scope=' + c.owner(row) + '/Text'
                units = sentence_units(row.get('Text'))
                if units is None:
                    result[path] = None
                elif result.get(path, []) is not None:
                    result[path].extend(units)
        return result

    ps, rs = streams(prediction), streams(reference)
    aligned_paths = set()
    for path in ps.keys() & rs.keys():
        left, right = ps[path], rs[path]
        if not left or not right or Counter(left) == Counter(right):
            continue
        # Exact complete-text equality only; no substring, token-overlap,
        # partial-content or cross-owner credit. Missing/extra text cannot pass.
        # The equality gate is symmetric. Count the fixed reference assertions,
        # never let a finer model partition increase reference weight or TP.
        if ' '.join(left) != ' '.join(right):
            continue
        for key in [key for key in p if key[0] == path]:
            del p[key]
        for unit, multiplicity in Counter(right).items():
            p[path, unit] = multiplicity
        aligned_paths.add(path)
    common, details = p & r, []
    for outcome, counts in [('TP',common),('FP',p-common),('FN',r-common)]:
        for (path, value), n in sorted(counts.items()):
            details.extend(dict(outcome=outcome, prediction=value if outcome!='FN' else None,
                                reference=value if outcome!='FP' else None,
                                prediction_path=path if outcome!='FN' else None,
                                reference_path=path if outcome!='FP' else None,
                                method='thematic_r2_scoped_exact_partition' if path in aligned_paths else 'thematic_r2_scoped') for _ in range(n))
    tp, fp, fn = sum(common.values()), sum((p-common).values()), sum((r-common).values())
    div = lambda a,b: a/b if b else None
    return dict(fact_based_policy=FACT_POLICY, fact_based_tp=tp, fact_based_fp=fp, fact_based_fn=fn,
                reference_facts=tp+fn, fact_based_precision=div(tp,tp+fp), fact_based_recall=div(tp,tp+fn),
                fact_based_f1=div(2*tp,2*tp+fp+fn), details=details)
