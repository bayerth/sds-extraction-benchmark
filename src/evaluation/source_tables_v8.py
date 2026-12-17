"""Complete source-table v8: OEL and source-preserved DNEL/PNEC tables.

Isolated from v6/v7 to preserve their scientific replay behavior.
"""
from collections import Counter
from src.evaluation.normalization import norm_text, is_empty, values_match, content_units
from src.evaluation.record_alignment import assignment

SOURCE_TABLE_POLICY = 'record-aligned-source-tables-v8'
SOURCE_TABLE_FACT_POLICY = 'source-table-anchored-facts-v6'
OEL_FIELD = 'Occupational_Exposure_Limits'
DNEL_FIELD = 'DNEL_and_PNEC'
TABLE_FIELDS = (OEL_FIELD, DNEL_FIELD)
TABLE_KEYS = {'Source_Heading', 'Context', 'Columns', 'Rows'}


def contains_dnel_source_table_reference(reference):
    """Recognize the scoped new reference shape, not arbitrary picture/table keys."""
    if not isinstance(reference, dict): return False
    section = reference.get('08_EXPOSURE_CONTROLS_PERSONAL_PROTECTION', {})
    scope = section.get('8.1', {}) if isinstance(section,dict) else {}
    entries = scope.get(DNEL_FIELD,[]) if isinstance(scope,dict) else []
    return isinstance(entries,list) and any(isinstance(t,dict) and {'Columns','Rows'} <= set(t) for t in entries)


def requires_current_dnel_policy(reference):
    if not contains_dnel_source_table_reference(reference):return False
    tables=reference['08_EXPOSURE_CONTROLS_PERSONAL_PROTECTION']['8.1'][DNEL_FIELD]
    new_measures={norm_text(h) for h in ('Limit value','Umweltkompartiment / Wert')}
    return any(any(c.get('Source_Header') is None or norm_text(c.get('Source_Header')) in new_measures
                   for c in table.get('Columns',[]) if isinstance(c,dict)) for table in tables)


def pairs(predicted, reference, evidence):
    """One-to-one maximum-cardinality matching, then maximum compatible evidence."""
    scores = {(i, j): evidence(p, r) for i, r in enumerate(reference) for j, p in enumerate(predicted)}
    scores = {k: v for k, v in scores.items() if v is not None}
    bonus = (max(scores.values(), default=0) + 1) * (min(len(predicted), len(reference)) + 1)
    weights = [[bonus + scores[i, j] if (i, j) in scores else -bonus for j in range(len(predicted))]
               + [0] * len(reference) for i in range(len(reference))]
    return [(i, j) for i, j in assignment(weights) if (i, j) in scores]


def _context_sequence(table):
    entries = table.get('Context', [])
    return [(norm_text(e.get('Label')) if e.get('Label') is not None else None,
             norm_text(e.get('Value'))) for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []


def _context(table):
    return Counter(_context_sequence(table))


def _columns(table):
    """Column identity is printed heading + occurrence, or position if unheaded."""
    seen = Counter(); columns = []; links = {}; invalid = []
    items = table.get('Columns', [])
    if not isinstance(items, list): return [], {}, ['Columns is not an array']
    ids = Counter(c.get('Column_ID') for c in items if isinstance(c, dict) and isinstance(c.get('Column_ID'), str))
    for i, col in enumerate(items):
        if not isinstance(col, dict): invalid.append(f'Columns[{i}] is not an object'); continue
        header = col.get('Source_Header')
        key = ('header', norm_text(header)) if isinstance(header, str) else ('unheaded', i)
        seen[key] += 1; key = (*key, seen[key])
        columns.append((key, col, i))
        cid = col.get('Column_ID')
        if not isinstance(cid, str) or ids[cid] != 1: invalid.append(f'Columns[{i}] invalid/duplicate Column_ID')
        else: links[cid] = key
        if set(col) - {'Column_ID', 'Source_Header'}: invalid.append(f'Columns[{i}] has unknown keys')
        if 'Source_Header' not in col or header is not None and not isinstance(header, str):invalid.append(f'Columns[{i}] invalid Source_Header')
    return columns, links, invalid


def _row(row, links):
    values = {}; invalid = []
    if not isinstance(row, dict): return {}, ['Row is not an object']
    cells = row.get('Cells', [])
    if not isinstance(cells, list): return {}, ['Cells is not an array']
    ids = Counter(c.get('Column_ID') for c in cells if isinstance(c, dict) and isinstance(c.get('Column_ID'), str))
    for i, cell in enumerate(cells):
        if not isinstance(cell, dict):invalid.append(f'Cells[{i}] is not an object');continue
        cid = cell.get('Column_ID')
        if not isinstance(cid, str) or cid not in links or ids[cid] != 1:
            invalid.append(f'Cells[{i}] dangling/duplicate Column_ID');continue
        if 'Value' not in cell:invalid.append(f'Cells[{i}] missing Value');continue
        values[links[cid]] = cell['Value']
        if set(cell) - {'Column_ID', 'Value'}:invalid.append(f'Cells[{i}] has unknown keys')
    if set(row) - {'Cells', 'Notes'}:invalid.append('Row has unknown keys')
    return values, invalid


def validate_table_links(table):
    """Cross-field constraints JSON Schema cannot express; do not silently repair."""
    columns, links, errors = _columns(table)
    rows = table.get('Rows', [])
    if not isinstance(rows, list):return errors + ['Rows is not an array']
    for i, row in enumerate(rows):
        values, bad = _row(row, links);errors.extend(f'Rows[{i}]: {s}' for s in bad)
        if set(values) != {c[0] for c in columns}:errors.append(f'Rows[{i}]: incomplete column coverage')
    return errors


def _row_signatures(table):
    """Semantic cell signatures for tie-breaking within identical table scope."""
    _,links,_=_columns(table)
    rows=table.get('Rows',[]) if isinstance(table.get('Rows'),list) else []
    signatures=[]
    for row in rows:
        if not isinstance(row,dict):continue
        values,_=_row(row,links)
        cells=tuple(sorted((repr(key),repr((type(value).__name__,norm_text(value)))) for key,value in values.items()))
        notes=tuple(sorted((repr(unit),count) for unit,count in content_units(row.get('Notes')).items()))
        signatures.append((cells,notes))
    return Counter(signatures)


def score_source_tables(result, prediction, reference, path, pred_path, ref_path,
                        present=True, expected=True, ordered=True):
    """Score table metadata, headings, row-associated cells and notes separately."""
    if not isinstance(reference, list) or any(not isinstance(t, dict) or not TABLE_KEYS <= set(t) for t in reference):
        raise ValueError('Source-table v8 requires migrated v2 reference tables')
    for t in reference:
        errors = validate_table_links(t)
        if errors:raise ValueError(f'Invalid reference table links: {errors}')
    preds = prediction if isinstance(prediction, list) else []
    if not preds and not reference:
        result.add(path, prediction, reference, present, expected, ordered=ordered);return

    def emit(suffix, p, g, pp=True, gp=True, order=ordered, psuffix=None):
        result.add(path+suffix, p, g, pp, gp, prediction_field=pred_path+(suffix if psuffix is None else psuffix),
                   reference_field=ref_path+suffix, ordered=order)

    def table_evidence(p, r):
        if not isinstance(p, dict):return None
        if path.endswith('8.1.'+DNEL_FIELD):
            headers = r.get('Columns',[])
            if any(c.get('Source_Header') is None for c in headers if isinstance(c,dict)):
                # Headerless worker/environment groups encode essential scope in the caption.
                if not values_match(p.get('Source_Heading'),r.get('Source_Heading')):return None
        pc, rc = _context(p), _context(r)
        # Contradictory explicit table context (country/reagent) never donates cells.
        if pc != rc:return None
        a, _, _ = _columns(p);b, _, _ = _columns(r)
        overlap = len({c[0] for c in a} & {c[0] for c in b})
        heading = values_match(p.get('Source_Heading'), r.get('Source_Heading'))
        if not (overlap or heading):return None
        row_overlap=sum((_row_signatures(p)&_row_signatures(r)).values())
        return 1000*(10*overlap+int(heading))+min(row_overlap,999)

    matched = dict(pairs(preds, reference, table_evidence))
    used = set(matched.values())
    for ti, ref in enumerate(reference):
        pj = matched.get(ti); pred = preds[pj] if pj is not None else {}
        order = ordered and pj == ti
        base = f'[{ti}]'
        pbase = f'[{pj}]' if pj is not None else base
        emit(base+'.Source_Heading', pred.get('Source_Heading'), ref['Source_Heading'],
             pj is not None and 'Source_Heading' in pred, True, order, pbase+'.Source_Heading')
        # Context entries use original labels/values; order matters only for EM.
        emit(base+'.Context', sorted(_context(pred).elements(), key=str), sorted(_context(ref).elements(), key=str),
             pj is not None and 'Context' in pred, True, order and _context_sequence(pred) == _context_sequence(ref), pbase+'.Context')
        pcs, plinks, errors = _columns(pred);rcs, rlinks, _ = _columns(ref)
        pm = {key:(col, i) for key,col,i in pcs};rm = {key:(col, i) for key,col,i in rcs}
        for key,(col,ci) in rm.items():
            value,pi = pm.get(key,({},None))
            emit(base+f'.Columns[{ci}].Source_Header',value.get('Source_Header'),col['Source_Header'],
                 key in pm,True,order and pi==ci,pbase+f'.Columns[{pi}].Source_Header')
        for key,(col,ci) in pm.items():
            if key not in rm:emit(base+f'.Columns[extra:{ci}].Source_Header',col.get('Source_Header') if col.get('Source_Header') is not None else 'extra unheaded column',None,True,False,False,pbase+f'.Columns[{ci}].Source_Header')
        prows = pred.get('Rows', []) if isinstance(pred.get('Rows'),list) else []
        rrows = ref['Rows']
        pv = [_row(row,plinks) for row in prows];rv = [_row(row,rlinks)[0] for row in rrows]
        anchor = rcs[0][0] if rcs else None
        def row_evidence(p,r):
            if path.endswith('8.1.'+DNEL_FIELD):
                measures = {norm_text(h) for h in ('Threshold level','Value','Wert','DNEL','PNEC','Limit value','Umweltkompartiment / Wert')}
                notes = {norm_text(h) for h in ('Note','Notes','Remark','Remarks','Bemerkungen','Anmerkungen','Additional comments','Zusätzliche Hinweise')}
                identity = {key for key,_,_ in rcs if key[0]=='header' and key[1] not in measures | notes}
                # Unheaded source matrices in this corpus are key(s)/value layouts.
                # Never use the rightmost quantity cell to identify a row.
                identity |= {key for key,_,ci in rcs if key[0]=='unheaded' and ci<len(rcs)-1}
                shared_identity = {key for key in identity & set(p) & set(r) if not is_empty(p[key]) and not is_empty(r[key])}
                if any(not values_match(p[key],r[key]) for key in shared_identity):return None
                distinguishing = shared_identity - {key for key in shared_identity if key[0]=='header' and key[1]==norm_text('Endpoint')}
                if len(rrows)>1 and not distinguishing:return None
                matched = sum(values_match(p[k],r[k]) for k in set(p)&set(r) if not is_empty(r[k]))
                return 100*len(shared_identity)+matched if shared_identity or len(rrows)==len(prows)==1 else None
            if anchor in p and anchor in r and not is_empty(p[anchor]) and not is_empty(r[anchor]) and not values_match(p[anchor],r[anchor]):return None
            shared = set(p)&set(r)
            equal = sum(values_match(p[k],r[k]) for k in shared if not is_empty(r[k]))
            # Equal nulls alone cannot identify a row, except a unique one-row table.
            return equal if equal else (0 if len(prows)==len(rrows)==1 else None)
        rpairs = dict(pairs([v for v,_ in pv],rv,row_evidence));used_rows=set(rpairs.values())
        ambiguous=set()
        for ri,rvalues in enumerate(rv):
            candidates=[row_evidence(pvalues,rvalues) for pvalues,_ in pv]
            candidates=[score for score in candidates if score is not None]
            if candidates and candidates.count(max(candidates))>1:ambiguous.add(ri)
        for ri,rvalues in enumerate(rv):
            pi=rpairs.get(ri);pvalues=pv[pi][0] if pi is not None else {}
            row_order=order and pi==ri and all(pm.get(k,({},None))[1]==ci for k,(_,ci) in rm.items());start=len(result.fields)
            cell_positions = {plinks.get(c.get('Column_ID')):j for j,c in enumerate(prows[pi].get('Cells',[])) if isinstance(c,dict)} if pi is not None and isinstance(prows[pi],dict) else {}
            for key,(_,ci) in rm.items():
                emit(base+f'.Rows[{ri}].Cells[{ci}].Value',pvalues.get(key),rvalues[key],key in pvalues,True,row_order and cell_positions.get(key)==ci,pbase+f'.Rows[{pi}].Cells[{cell_positions.get(key)}].Value')
            for key,value in pvalues.items():
                if key not in rm and not is_empty(value):emit(base+f'.Rows[{ri}].Cells[extra:{key}].Value',value,None,True,False,False)
            prow=prows[pi] if pi is not None and isinstance(prows[pi],dict) else {}
            emit(base+f'.Rows[{ri}].Notes',prow.get('Notes'),rrows[ri]['Notes'],pi is not None and 'Notes' in prow,True,row_order,pbase+f'.Rows[{pi}].Notes')
            complete=all(f['outcome'] in ('TP','TN') for f in result.fields[start:])
            result.counts['matched_records' if pi is not None else 'missing_records']+=1
            result.counts['complete_records']+=int(complete)
            result.counts['reordered_records']+=int(pi is not None and pi!=ri)
            result.counts['ambiguous_records']+=int(ri in ambiguous)
            result.records.append(dict(table=path+base+'.Rows',reference_index=ri,prediction_index=pi,status='matched' if pi is not None else 'missing',complete=complete,ambiguous=ri in ambiguous,hard_keys=[],context_keys=[]))
        for pi,(vals,bad) in enumerate(pv):
            errors.extend(f'Rows[{pi}]: {e}' for e in bad)
            if pi not in used_rows:
                result.counts['extra_records']+=1
                for key,value in vals.items():
                    if not is_empty(value):emit(base+f'.Rows[extra:{pi}].Cells[{key}].Value',value,None,True,False,False)
                notes=prows[pi].get('Notes') if isinstance(prows[pi],dict) else None
                if not is_empty(notes):emit(base+f'.Rows[extra:{pi}].Notes',notes,None,True,False,False)
                if not vals and is_empty(notes):emit(base+f'.Rows[extra:{pi}]#invalid','extra row',None,True,False,False)
        errors.extend('Unknown table key '+str(k) for k in set(pred)-TABLE_KEYS)
        if 'Context' in pred and not isinstance(pred['Context'],list):errors.append('Context is not an array')
        elif isinstance(pred.get('Context'),list):
            for i,entry in enumerate(pred['Context']):
                if not isinstance(entry,dict) or set(entry)!={'Label','Value'}:errors.append(f'Context[{i}] is malformed')
        if pj is not None and 'Rows' not in pred and not rrows:
            emit(base+'.Rows',None,rrows,False,True,False)
        for ei,error in enumerate(errors):emit(base+f'#invalid:{ei}',error,None,True,False,False)
    for pi,pred in enumerate(preds):
        if pi in used:continue
        # Extra tables contribute their populated content, never null-cell TN.
        start = len(result.fields)
        if isinstance(pred,dict):
            if not is_empty(pred.get('Source_Heading')):emit(f'[extra:{pi}].Source_Heading',pred['Source_Heading'],None,True,False,False,f'[{pi}].Source_Heading')
            if _context(pred):emit(f'[extra:{pi}].Context',sorted(_context(pred).elements(),key=str),None,True,False,False,f'[{pi}].Context')
            cols,links,bad=_columns(pred)
            for _,col,ci in cols:
                if col.get('Source_Header') is not None:emit(f'[extra:{pi}].Columns[{ci}].Source_Header',col['Source_Header'],None,True,False,False,f'[{pi}].Columns[{ci}].Source_Header')
            rows=pred.get('Rows',[]) if isinstance(pred.get('Rows'),list) else []
            for ri,row in enumerate(rows):
                vals,_=_row(row,links)
                result.counts['extra_records']+=1
                for key,value in vals.items():
                    if not is_empty(value):emit(f'[extra:{pi}].Rows[{ri}].Cells[{key}].Value',value,None,True,False,False)
                if isinstance(row,dict) and not is_empty(row.get('Notes')):emit(f'[extra:{pi}].Rows[{ri}].Notes',row['Notes'],None,True,False,False)
        if len(result.fields)==start:emit(f'[extra:{pi}]#invalid','extra or malformed table',None,True,False,False)
    if present and not isinstance(prediction,list):emit('#invalid','Tables is not an array',None,True,False,False)


def evaluate_source_table_facts(prediction, reference):
    """Keep v3 outside OEL/DNEL/PNEC; score table content only inside matched column/row scope."""
    from copy import deepcopy
    from src.evaluation.field_evaluation import evaluate_fields
    from src.evaluation.fact_based import evaluate_fact_based
    from src.evaluation.normalization import content_units
    root = '08_EXPOSURE_CONTROLS_PERSONAL_PROTECTION'
    p, g = deepcopy(prediction), deepcopy(reference)
    def scope(document):
        section = document.get(root,{}) if isinstance(document,dict) else {}
        return section.get('8.1',{}) if isinstance(section,dict) else {}
    ps, gs = scope(p), scope(g)
    removed_p = {key:ps.pop(key) for key in TABLE_FIELDS if isinstance(ps,dict) and key in ps}
    removed_g = {key:gs.pop(key) for key in TABLE_FIELDS if isinstance(gs,dict) and key in gs}
    outside = evaluate_fact_based(p,g)
    if not removed_g:
        outside['fact_based_policy'] = SOURCE_TABLE_FACT_POLICY
        return outside
    tables = evaluate_fields({root:{'8.1':removed_p}},
                             {root:{'8.1':removed_g}},policy=SOURCE_TABLE_POLICY)
    details = outside['details']
    for field in tables.fields:
        pred = content_units(field['pred']) if field['prediction_field'] is not None else Counter()
        ref = content_units(field['gt']) if field['reference_field'] is not None else Counter()
        common = pred & ref
        for outcome, units in [('TP',common),('FP',pred-common),('FN',ref-common)]:
            for unit, count in units.items():
                for _ in range(count):details.append(dict(outcome=outcome,method='source_table_column_row',
                    reference=unit if outcome!='FP' else None,prediction=unit if outcome!='FN' else None,
                    scope=field['field'],reference_path=field['reference_field'],prediction_path=field['prediction_field']))
    counts=Counter(row['outcome'] for row in details)
    tp,fp,fn=(counts[k] for k in ('TP','FP','FN'))
    div=lambda a,b:a/b if b else None
    return dict(fact_based_policy=SOURCE_TABLE_FACT_POLICY,fact_based_tp=tp,fact_based_fp=fp,
                fact_based_fn=fn,fact_based_precision=div(tp,tp+fp),fact_based_recall=div(tp,tp+fn),
                fact_based_f1=div(2*tp,2*tp+fp+fn),reference_facts=tp+fn,details=details)
