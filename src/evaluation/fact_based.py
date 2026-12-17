"""Additional conservative reference-fact scoring; never changes strict outcomes."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import re

from src.evaluation.normalization import norm_text, sentence_units
from src.evaluation.record_alignment import HARD_KEYS

FACT_BASED_POLICY = 'anchored-reference-facts-v3'
# Keep study associations, rather than finding a matching number anywhere in JSON.
ASSOCIATION_KEYS = frozenset(('Route', 'Route_of_Exposure', 'Species_or_System',
    'Organism_or_Species', 'Test_or_Result_Type', 'Exposure_Duration', 'Observation_Period'))
IDENTITY_KEYS = HARD_KEYS | ASSOCIATION_KEYS


@dataclass
class Fact:
    scope: tuple
    field: str
    text: str
    path: str
    prose: bool = False


def _units(value):
    if isinstance(value, str):
        return sentence_units(value) or []
    return [json.dumps(value, sort_keys=True, ensure_ascii=False)]


def extract_facts(document):
    """Nonempty assertions only; null/empty arrays never generate TN or facts."""
    facts = []

    def visit(value, path, scope=(), record=False):
        if value is None or value == [] or value == '':
            return
        if isinstance(value, dict):
            for key, child in value.items():
                if record and key in IDENTITY_KEYS and not isinstance(child, (dict, list)):
                    continue
                visit(child, f'{path}.{key}' if path else key, scope)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                if isinstance(child, dict):
                    identity = tuple(sorted((k, norm_text(v)) for k, v in child.items()
                        if k in IDENTITY_KEYS and v is not None and not isinstance(v, (dict, list)) and v != ''))
                    # Anonymous records cannot donate values to a different anonymous row.
                    identity = identity or (('@row', str(index)),)
                    child_scope = scope + ((path, identity),)
                    before = len(facts)
                    visit(child, f'{path}[{index}]', child_scope, True)
                    if len(facts) == before and any(v is not None and v != [] and v != '' for v in child.values()):
                        facts.append(Fact(child_scope, '@entity', '@entity', f'{path}[{index}]'))
                elif child is not None and child != '':
                    for text in _units(child):
                        field = re.sub(r'\[\d+\]', '', path)
                        facts.append(Fact(scope, field, text, f'{path}[{index}]', not scope))
        else:
            for text in _units(value):
                facts.append(Fact(scope, re.sub(r'\[\d+\]', '', path), text, path, not scope))

    visit(document, '')
    return facts


def _pattern(text):
    left = r'(?<!\w)' if text and re.match(r'\w', text[0]) else ''
    right = r'(?!\w)' if text and re.match(r'\w', text[-1]) else ''
    return re.compile(left + re.escape(text) + right)


def _negated(text, start, end):
    # Do not turn "not <positive reference fact>" into a TP via substring matching.
    before = text[:start].rstrip(' ,;:')
    after = text[end:].lstrip(' ,;:')
    clause = re.split(r'[,;:.]', before)[-1]
    return bool(re.search(r'\b(?:not|no|without|neither|kein|keine|nicht)\b', clause, re.I)
                or re.match(r'^(?:(?:is|are|was|were)\s+not\b|(?:is|are)\s+absent\b)', after, re.I))


def evaluate_fact_based(prediction, reference, policy=FACT_BASED_POLICY):
    """Lexical, relation-anchored multiset matching with separately audited residue FP."""
    from src.evaluation.source_tables_v8 import (SOURCE_TABLE_FACT_POLICY as complete_fact_policy,
        evaluate_source_table_facts as evaluate_complete_facts, requires_current_dnel_policy)
    if policy == complete_fact_policy:
        return evaluate_complete_facts(prediction, reference)
    if requires_current_dnel_policy(reference):
        raise ValueError(f'Current DNEL/PNEC tables require fact policy {complete_fact_policy}')
    from src.evaluation.source_tables_v7 import (SOURCE_TABLE_FACT_POLICY as extended_fact_policy,
        contains_dnel_source_table_reference, evaluate_source_table_facts as evaluate_extended_facts)
    if policy == extended_fact_policy:
        return evaluate_extended_facts(prediction, reference)
    if contains_dnel_source_table_reference(reference):
        raise ValueError(f"DNEL/PNEC source tables require fact policy {extended_fact_policy}")
    if policy != FACT_BASED_POLICY:
        from src.evaluation.source_tables import SOURCE_TABLE_FACT_POLICY, evaluate_source_table_facts
        if policy != SOURCE_TABLE_FACT_POLICY:
            raise ValueError(f"Unknown fact policy: {policy}")
        return evaluate_source_table_facts(prediction, reference)
    from src.evaluation.source_tables import contains_source_table_reference, SOURCE_TABLE_FACT_POLICY
    if contains_source_table_reference(reference):
        raise ValueError(f"Source-table v2 references require fact policy {SOURCE_TABLE_FACT_POLICY}")
    expected = extract_facts(reference)
    predicted = extract_facts(prediction)
    used = set()
    details = []
    by_slot = defaultdict(list)
    labels = defaultdict(set)
    for index, fact in enumerate(expected):
        by_slot[fact.scope, fact.field].append(index)
        # Relocation is deliberately limited to a unique single named identity.
        # Multi-identity studies retain all identities/associations in structured form.
        if len(fact.scope) == 1:
            identity = fact.scope[0][1]
            if len(identity) == 1 and identity[0][0] in HARD_KEYS and len(identity[0][1]) >= 4:
                labels[identity[0][1]].add(fact.scope)
    labels = {label: next(iter(scopes)) for label, scopes in labels.items() if len(scopes) == 1}
    scope_candidates = defaultdict(list)
    for i, fact in enumerate(expected):
        if fact.scope:
            scope_candidates[fact.scope].append(i)

    def emit(outcome, pred=None, ref=None, **extra):
        details.append(dict(outcome=outcome, reference_path=ref.path if ref else None,
            prediction_path=pred.path if pred else None, reference=ref.text if ref else None,
            prediction=pred.text if pred else None, scope=repr(ref.scope if ref else pred.scope), **extra))

    def consume(pred, text, candidates, method, strip_prefix=False):
        hits = []
        for i in candidates:
            ref = expected[i]
            if ref.text == '@entity':
                if text == '@entity':
                    hits.append((0, len(text), i))
                continue
            # A changed comparator, unit or embedded number is not a partially
            # correct numeric assertion. Numeric units require whole-unit equality.
            if re.search(r'\d', ref.text) and text != ref.text:
                continue
            for match in _pattern(ref.text).finditer(text):
                # Unstructured fields are assertions, not bags of numeric tokens.
                anchored = pred.scope or method in ('explicit_named_relation', 'adjacent_named_relation')
                if (anchored or text == ref.text) and not _negated(text, match.start(), match.end()):
                    hits.append((match.start(), match.end(), i))
        covered = []
        # Prefer longest exact units; then deterministic reference order. No fuzzy synonyms.
        for start, end, i in sorted(hits, key=lambda h: (-(h[1]-h[0]), h[0], h[2])):
            if any(start < b and end > a for a, b in covered):
                continue
            # Identical reference units are distinct occurrences; use any unclaimed copy.
            alternatives = [j for j in candidates if expected[j].text == expected[i].text and j not in used]
            chosen = alternatives[0] if alternatives else i
            covered.append((start,end))
            if chosen not in used:
                used.add(chosen)
                emit('TP', pred, expected[chosen], method=method)
            else:
                emit('FP', pred, expected[chosen], method='duplicate_fact')
        residual = text
        for start,end in sorted(covered, reverse=True):
            residual = residual[:start] + ' ' * (end-start) + residual[end:]
        residual = re.sub(r'\b(?:and|or|und|oder)\b', ' ', residual)
        residual = residual.strip(' \t\n,;:.|/-()[]')
        if residual:
            emit('FP', pred, method='unmatched_residue', residue=residual)
        return bool(covered) and not residual

    # Scope may continue across adjacent strings in the same narrative array only.
    active = {}
    for pred in predicted:
        if not pred.prose:
            candidates = by_slot.get((pred.scope,pred.field), [])
            consume(pred,pred.text,candidates,'structured_same_relation')
            continue
        parent = re.sub(r'\[\d+\]$', '', pred.path)
        same_slot = by_slot.get((pred.scope, pred.field), [])
        # A complete own-field assertion outranks incidental glossary names.
        # Include consumed candidates so duplicates remain FP, never donations
        # to an unrelated named relation. This does not relax lexical matching.
        if any(expected[i].text == pred.text for i in same_slot):
            consume(pred, pred.text, same_slot, 'same_field_exact')
            active.pop(parent, None)
            continue
        found = []
        for label, scope in labels.items():
            found.extend((m.start(),m.end(),scope) for m in _pattern(label).finditer(pred.text)
                         if not _negated(pred.text,m.start(),m.end()))
        if found:
            found.sort(key=lambda h:(h[0],-(h[1]-h[0])))
            nonoverlap = []
            for item in found:
                if nonoverlap and item[0] < nonoverlap[-1][1]:
                    continue
                nonoverlap.append(item)
            prefix = pred.text[:nonoverlap[0][0]].strip(' ,;:')
            if prefix:
                consume(pred,prefix,by_slot.get((pred.scope,pred.field),[]),'same_field')
            for n,(start,end,scope) in enumerate(nonoverlap):
                active[parent] = scope
                text = pred.text[end:nonoverlap[n+1][0] if n+1<len(nonoverlap) else len(pred.text)].strip(' ,;:')
                # A contradictory/unknown heading is not evidence for the previous label.
                if ':' in text and text.index(':') < min((text.find(expected[i].text) for i in scope_candidates[scope] if expected[i].text in text),default=len(text)):
                    emit('FP',pred,method='unresolved_heading',residue=text)
                    active.pop(parent,None)
                elif text:
                    consume(pred,text,scope_candidates[scope],'explicit_named_relation')
            continue
        if parent in active:
            scope = active[parent]
            # Carry a label only for bare answer items, never a new unknown heading.
            if ':' not in pred.text:
                if not consume(pred,pred.text,scope_candidates[scope],'adjacent_named_relation'):
                    active.pop(parent,None)
                continue
            active.pop(parent,None)
        consume(pred,pred.text,by_slot.get((pred.scope,pred.field),[]),'same_field')
    for i, ref in enumerate(expected):
        if i not in used:
            emit('FN',ref=ref)
    counts = Counter(row['outcome'] for row in details)
    tp,fp,fn = (counts[k] for k in ('TP','FP','FN'))
    div = lambda a,b:a/b if b else None
    return dict(fact_based_policy=FACT_BASED_POLICY, fact_based_tp=tp,fact_based_fp=fp,fact_based_fn=fn,
        fact_based_precision=div(tp,tp+fp),fact_based_recall=div(tp,tp+fn),
        fact_based_f1=div(2*tp,2*tp+fp+fn),reference_facts=len(expected),details=details)


def check_fact_policy_output(output_dir, policy=FACT_BASED_POLICY):
    """Reject cross-policy overwrites before changing any evaluation artifacts."""
    import csv
    from pathlib import Path
    root = Path(output_dir)
    if not root.exists():
        return
    for path in root.rglob('fact_based_summary.json'):
        previous = json.loads(path.read_text(encoding='utf-8')).get('fact_based_policy')
        if previous != policy:
            raise ValueError(f'{path} uses {previous}; choose a fresh --output-dir for {policy}')
    for path in root.rglob('fact_based_runs.csv'):
        with path.open(newline='', encoding='utf-8') as stream:
            if any(row.get('fact_based_policy') != policy for row in csv.DictReader(stream)):
                raise ValueError(f'{path} uses another/unknown fact policy; choose a fresh --output-dir')


def write_fact_based_reports(output_dir, runs, facts, policy=FACT_BASED_POLICY):
    """Separate sidecars; never modifies strict run/field counts or old fact_* metrics."""
    import csv
    from pathlib import Path
    output_dir = Path(output_dir)
    check_fact_policy_output(output_dir, policy)
    output_dir.mkdir(parents=True,exist_ok=True)
    def write(name, rows):
        keys=list(dict.fromkeys(key for row in rows for key in row))
        with (output_dir/name).open('w',newline='',encoding='utf-8') as stream:
            writer=csv.DictWriter(stream,fieldnames=keys)
            writer.writeheader()
            writer.writerows(rows)
    write('fact_based_runs.csv',runs)
    write('fact_based_facts.csv',facts)
    grouped=defaultdict(list)
    for row in runs:
        grouped[row['model'],row['strategy'],row['prompt_variant'],row['prompt_layout'],row['output_mode'],
                str(row.get('protocol','')),str(row.get('fixed_example_section') or ''),str(row.get('schema_sha256') or '')].append(row)
    lines=['# Additional fact-based evaluation','',f'Policy: `{policy}`. Strict scoring is unchanged.',
        'Only reference-relative nonempty facts count; no TN. Unmatched residue FP units are lexical blocks, not validated hallucinations.',
        'API failures and missing references are excluded; schema-invalid parsed predictions remain included. See docs/fact_based_evaluation.md.','',
        '| Model | Strategy | Variant / layout / output | Requests | TP | FP | FN | Precision | Recall | F1 |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for key, rows in sorted(grouped.items()):
        tp,fp,fn=(sum(r['fact_based_'+k] for r in rows) for k in ('tp','fp','fn'))
        fmt=lambda a,b:f'{a/b:.4f}' if b else 'n/a'
        lines.append('| '+' | '.join([key[0],key[1],' / '.join(key[2:]),str(len(rows)),str(tp),str(fp),str(fn),fmt(tp,tp+fp),fmt(tp,tp+fn),fmt(2*tp,2*tp+fp+fn)])+' |')
    (output_dir/'fact_based_summary.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (output_dir/'fact_based_summary.json').write_text(json.dumps(dict(fact_based_policy=policy,runs=runs),indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
