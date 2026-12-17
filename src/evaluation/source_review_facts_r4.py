"""R4-owned lexical record facts with explicit country and study attribution."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import re

from src.evaluation.normalization import norm_text, sentence_units
from src.evaluation.record_alignment import HARD_KEYS

FACT_BASED_POLICY = 'r4-internal-record-facts-v1'
# Keep study associations, rather than finding a matching number anywhere in JSON.
ASSOCIATION_KEYS = frozenset(('Route', 'Route_of_Exposure', 'Species_or_System',
    'Organism_or_Species', 'Test_or_Result_Type', 'Exposure_Duration', 'Observation_Period'))
IDENTITY_KEYS = HARD_KEYS | ASSOCIATION_KEYS | frozenset(('Jurisdiction', 'Country_or_Region', 'Role'))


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
    if policy != FACT_BASED_POLICY:
        raise ValueError('Unknown R4 internal fact policy')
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

