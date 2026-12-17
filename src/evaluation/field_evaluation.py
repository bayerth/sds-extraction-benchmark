"""Versioned content evaluation with explicit presence and record provenance."""
from collections import Counter
from dataclasses import dataclass, field
import re

from src.evaluation import legacy_field_evaluation as legacy
from src.evaluation.legacy_field_evaluation import flatten, load_gt, schema_leaves
from src.evaluation.normalization import (content_units, exact_match, is_empty, norm_text,
                                          sentence_units, text_outcome, values_match)
from src.evaluation.record_alignment import align_records
from src.evaluation.source_tables import SOURCE_TABLE_POLICY, OEL_FIELD, score_source_tables, contains_source_table_reference
from src.evaluation.source_tables_v7 import (SOURCE_TABLE_POLICY as EXTENDED_SOURCE_TABLE_POLICY,
    DNEL_FIELD, TABLE_FIELDS, contains_dnel_source_table_reference,
    score_source_tables as score_extended_source_tables)

from src.evaluation.source_tables_v8 import (SOURCE_TABLE_POLICY as COMPLETE_SOURCE_TABLE_POLICY,
    score_source_tables as score_complete_source_tables, requires_current_dnel_policy)

EVALUATION_POLICY = "record-aligned-sentence-presence-v4"
OPTIONAL_FIELDS_POLICY = "record-aligned-sentence-presence-v5"
LEGACY_POLICY = legacy.EVALUATION_POLICY
EVALUATION_POLICIES = (EVALUATION_POLICY, OPTIONAL_FIELDS_POLICY, SOURCE_TABLE_POLICY, EXTENDED_SOURCE_TABLE_POLICY, COMPLETE_SOURCE_TABLE_POLICY, LEGACY_POLICY)
DIAGNOSTIC_COUNTS = ("matched_records", "complete_records", "missing_records", "extra_records",
                     "ambiguous_records", "reordered_records", "fact_tp", "fact_fp", "fact_fn",
                     "misplaced_record_candidates", "section_exact_matches", "evaluated_sections")


def diagnostic_metrics(counts):
    result = {name: counts.get(name, 0) for name in DIAGNOSTIC_COUNTS}
    div = lambda a, b: a / b if b else None
    matched, complete = result["matched_records"], result["complete_records"]
    predicted, expected = matched + result["extra_records"], matched + result["missing_records"]
    result.update(record_precision=div(complete, predicted), record_recall=div(complete, expected),
                  record_f1=div(2 * complete, predicted + expected),
                  record_alignment_recall=div(matched, expected),
                  fact_precision=div(result["fact_tp"], result["fact_tp"] + result["fact_fp"]),
                  fact_recall=div(result["fact_tp"], result["fact_tp"] + result["fact_fn"]),
                  fact_f1=div(2 * result["fact_tp"], 2 * result["fact_tp"] + result["fact_fp"] + result["fact_fn"]))
    return result


@dataclass
class Evaluation:
    fields: list = field(default_factory=list)
    records: list = field(default_factory=list)
    misplaced_candidates: list = field(default_factory=list)
    counts: Counter = field(default_factory=Counter)

    def add(self, path, pred, gt, pred_present, gt_present, *, prediction_field=None,
            reference_field=None, ordered=True, forced=None):
        if forced:
            outcome = forced
        elif not pred_present:
            outcome = "FN"
        elif is_empty(gt) and is_empty(pred):
            outcome = "TN"
        elif is_empty(gt):
            outcome = "FP"
        elif is_empty(pred):
            outcome = "FN"
        else:
            outcome = text_outcome(pred, gt) or ("TP" if values_match(pred, gt) else "WV")
        exact = bool(pred_present and gt_present and ordered and exact_match(pred, gt))
        missing = not pred_present
        self.fields.append(dict(field=path, outcome=outcome, gt=gt, pred=pred,
                                prediction_field=prediction_field if pred_present else None,
                                reference_field=reference_field if gt_present else None,
                                exact_match=int(exact), missing_field=int(missing),
                                missing_empty_field=int(missing and is_empty(gt))))
        self.counts[outcome] += 1
        self.counts["exact_matches"] += exact
        self.counts["missing_fields"] += missing
        self.counts["missing_empty_fields"] += missing and is_empty(gt)
        predicted, expected = content_units(pred) if pred_present else Counter(), content_units(gt) if gt_present else Counter()
        units = dict(fact_tp=sum((predicted & expected).values()),
                     fact_fp=sum((predicted - expected).values()), fact_fn=sum((expected - predicted).values()))
        self.fields[-1].update(units)
        self.counts.update(units)


def evaluate_fields(pred, gt, schema=None, threshold=1.0, policy=EVALUATION_POLICY):
    if policy not in EVALUATION_POLICIES:
        raise ValueError(f"Unknown evaluation policy: {policy}")
    if (schema or {}).get("schema_version") == "2.2.1" and policy != COMPLETE_SOURCE_TABLE_POLICY:
        raise ValueError(f"Schema2.2.1 source tables require --evaluation-policy {COMPLETE_SOURCE_TABLE_POLICY}")
    if policy != COMPLETE_SOURCE_TABLE_POLICY and requires_current_dnel_policy(gt):
        raise ValueError(f"Current DNEL/PNEC tables require --evaluation-policy {COMPLETE_SOURCE_TABLE_POLICY}")
    dnel_shape = (schema or {}).get("properties", {}).get("08_EXPOSURE_CONTROLS_PERSONAL_PROTECTION", {}).get("properties", {}).get("8.1", {}).get("properties", {}).get(DNEL_FIELD, {}).get("items", {}).get("properties", {})
    if policy not in (EXTENDED_SOURCE_TABLE_POLICY, COMPLETE_SOURCE_TABLE_POLICY) and (contains_dnel_source_table_reference(gt) or "Columns" in dnel_shape):
        raise ValueError(f"DNEL/PNEC source tables require --evaluation-policy {EXTENDED_SOURCE_TABLE_POLICY}")
    if policy not in (SOURCE_TABLE_POLICY, EXTENDED_SOURCE_TABLE_POLICY, COMPLETE_SOURCE_TABLE_POLICY):
        shape = (schema or {}).get("properties", {}).get("08_EXPOSURE_CONTROLS_PERSONAL_PROTECTION", {}).get("properties", {}).get("8.1", {}).get("properties", {}).get(OEL_FIELD, {}).get("items", {}).get("properties", {})
        if contains_source_table_reference(gt) or "Columns" in shape:
            raise ValueError(f"Source-table v2 references require --evaluation-policy {SOURCE_TABLE_POLICY}")
    result = Evaluation()
    if policy == LEGACY_POLICY:
        fp, fg = flatten(pred or {}), flatten(gt or {})
        for path, outcome, truth, value in legacy.compare(pred, gt, schema, threshold):
            result.add(path, value, truth, path in fp, path in fg, prediction_field=path,
                       reference_field=path, forced=outcome)
            item = result.fields[-1]
            exact = int(path in fp and path in fg and legacy.exact_match(value, truth))
            result.counts["exact_matches"] += exact - item["exact_match"]
            item["exact_match"] = exact
            missing_empty = int(path not in fp and legacy.is_empty(truth))
            result.counts["missing_empty_fields"] += missing_empty - item["missing_empty_field"]
            item["missing_empty_field"] = missing_empty
        # New diagnostic scores are deliberately unavailable under legacy semantics.
        for name in DIAGNOSTIC_COUNTS:
            result.counts.pop(name, None)
        for item in result.fields:
            for name in ("fact_tp", "fact_fp", "fact_fn"):
                item.pop(name, None)
        return result
    if threshold != 1.0:
        raise ValueError("Record-aligned evaluation requires match_threshold=1.0")
    result.counts.update(evaluated_sections=1, section_exact_matches=int(exact_match(pred, gt)))

    def join(prefix, name):
        return f"{prefix}.{name}" if prefix else name

    def visit(value, truth, shape, path, pp, gp, present=True, expected=True, ordered=True):
        shape = shape or {}
        if policy == COMPLETE_SOURCE_TABLE_POLICY and any(path.endswith("8.1."+key) for key in TABLE_FIELDS):
            score_complete_source_tables(result, value, truth, path, pp, gp, present, expected, ordered)
            return
        if policy == EXTENDED_SOURCE_TABLE_POLICY and any(path.endswith("8.1."+key) for key in TABLE_FIELDS):
            score_extended_source_tables(result, value, truth, path, pp, gp, present, expected, ordered)
            return
        if policy == SOURCE_TABLE_POLICY and path.endswith("8.1." + OEL_FIELD):
            score_source_tables(result, value, truth, path, pp, gp, present, expected, ordered)
            return
        props = shape.get("properties", {})
        object_items = lambda v: isinstance(v, list) and any(isinstance(item, dict) for item in v)
        item_type = shape.get("items", {}).get("type")
        infer_prediction_table = not shape or (shape.get("type") == "array" and item_type is None)
        is_table = item_type == "object" or object_items(truth) or (infer_prediction_table and object_items(value))
        if is_table:
            table(value, truth, shape.get("items", {}), path, pp, gp, present, expected, ordered)
        elif props or isinstance(truth, dict) or (isinstance(value, dict) and not expected):
            vd, td = value if isinstance(value, dict) else {}, truth if isinstance(truth, dict) else {}
            start = len(result.fields)
            for name in sorted(set(props) | set(vd) | set(td)):
                # An optional property absent from both existing containers has
                # no reference occurrence: exclude it from counts/denominators.
                # Do not suppress errors below a required missing container.
                if (policy in (OPTIONAL_FIELDS_POLICY, SOURCE_TABLE_POLICY, EXTENDED_SOURCE_TABLE_POLICY, COMPLETE_SOURCE_TABLE_POLICY) and (present or expected)
                        and name in props and name not in shape.get("required", [])
                        and name not in vd and name not in td):
                    continue
                visit(vd.get(name), td.get(name), props.get(name), join(path, name), join(pp, name), join(gp, name),
                      present and name in vd, expected and name in td, ordered)
            # A missing reference object is still an omission even if all its
            # children are optional and there is no child assertion to score.
            if (policy in (OPTIONAL_FIELDS_POLICY, SOURCE_TABLE_POLICY, EXTENDED_SOURCE_TABLE_POLICY, COMPLETE_SOURCE_TABLE_POLICY) and not present and expected
                    and len(result.fields) == start):
                result.add(path, value, truth, False, True, reference_field=gp)
            if present and not isinstance(value, dict) and not is_empty(value):
                result.add(path + "#invalid", value, None, True, False, prediction_field=pp)
        else:
            result.add(path, value, truth, present, expected, prediction_field=pp,
                       reference_field=gp, ordered=ordered)

    def table(value, truth, item_schema, path, pp, gp, present, expected, ordered):
        predicted = value if isinstance(value, list) else []
        reference = truth if isinstance(truth, list) else []
        if not predicted and not reference:
            result.add(path, value, truth, present, expected, prediction_field=pp,
                       reference_field=gp, ordered=ordered)
            return
        pairs, info = align_records(predicted, reference, item_schema.get("properties", {}))
        matched = dict(pairs)
        used = set(matched.values())
        for i, record in enumerate(reference):
            j = matched.get(i)
            start = len(result.fields)
            result.counts["matched_records" if j is not None else "missing_records"] += 1
            if j is not None:
                result.counts["reordered_records"] += i != j
                result.counts["ambiguous_records"] += i in info["ambiguous_reference_indices"]
            visit(predicted[j] if j is not None else None, record, item_schema,
                  f"{path}[{i}]", f"{pp}[{j}]" if j is not None else pp, f"{gp}[{i}]",
                  j is not None, True, ordered and i == j)
            complete = j is not None and all(f["outcome"] in ("TP", "TN") for f in result.fields[start:])
            result.counts["complete_records"] += complete
            result.records.append(dict(table=path, reference_index=i, prediction_index=j,
                status="matched" if j is not None else "missing", complete=complete,
                ambiguous=j is not None and i in info["ambiguous_reference_indices"], **info))
        for j, record in enumerate(predicted):
            if j in used:
                continue
            result.counts["extra_records"] += 1
            # Extra row paths cannot collide with reference-indexed paths.
            if isinstance(record, dict):
                for name, cell in flatten(record).items():
                    if not is_empty(cell):
                        result.add(f"{path}[extra:{j}].{name}", cell, None, True, False,
                                   prediction_field=f"{pp}[{j}].{name}", forced="FP")
                if not any(not is_empty(v) for v in flatten(record).values()):
                    result.add(f"{path}[extra:{j}]", record, None, True, False,
                               prediction_field=f"{pp}[{j}]", forced="FP")
            else:
                result.add(f"{path}[extra:{j}]", record, None, True, False,
                           prediction_field=f"{pp}[{j}]", forced="FP")
            result.records.append(dict(table=path, reference_index=None, prediction_index=j,
                                       status="extra", complete=False, ambiguous=False, **info))
        if present and not isinstance(value, list) and not is_empty(value):
            result.add(path + "#invalid", value, None, True, False, prediction_field=pp, forced="FP")

    visit(pred, gt, schema, "", "", "")
    result.counts["section_exact_matches"] = int(bool(result.counts["section_exact_matches"]) and
        all(item["outcome"] in ("TP", "TN") for item in result.fields))
    # Conservative placement diagnostic: one narrative item must contain every
    # populated identity/context value AND the result value. Never award credit.
    narrative = [(path, value) for path, value in flatten(pred or {}).items() if "[" not in path]
    for record in result.records:
        if record["status"] != "missing":
            continue
        reference_path = f"{record['table']}[{record['reference_index']}]"
        cells = [f for f in result.fields if f["reference_field"] and f["reference_field"].startswith(reference_path + ".")]
        identity = set(record["hard_keys"]) | set(record["context_keys"])
        required = {f["reference_field"].split(".")[-1]: f["gt"] for f in cells
                    if not is_empty(f["gt"]) and f["reference_field"].split(".")[-1] in identity | {"Value"}}
        if "Substance" not in required or "Value" not in required or not (set(required) - {"Substance", "Value"}):
            continue
        section = record["table"].split(".")[0]
        for target, text in narrative:
            if target.split(".")[0] != section:
                continue
            for block in text if isinstance(text, list) else [text]:
                if isinstance(block, str) and all(re.search(r"(?<!\w)" + re.escape(norm_text(v)) + r"(?!\w)", norm_text(block)) for v in required.values()):
                    result.misplaced_candidates.append(dict(reference_record=reference_path,
                        prediction_field=target, matched_context=required))
                    break
        result.counts["misplaced_record_candidates"] += any(
            item["reference_record"] == reference_path for item in result.misplaced_candidates)
    return result


def compare(pred, gt, schema=None, threshold=1.0):
    """Compatibility tuple view; consumers needing provenance use evaluate_fields."""
    return [(f["field"], f["outcome"], f["gt"], f["pred"]) for f in evaluate_fields(pred, gt, schema, threshold).fields]
