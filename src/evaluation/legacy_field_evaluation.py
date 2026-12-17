"""Shared field comparison and ground-truth lookup for extraction reports."""

import json
import math
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path


def norm_text(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([,;:/()\-])\s*", r"\1", s)
    return s.strip(" .;,")


def is_empty(v):
    return v is None or v == "" or v == [] or v == {} or (
        isinstance(v, str) and v.strip().lower() in ("null", "none", "n/a", "not available"))


def _sim(a, b):
    return 1.0 if a == b else SequenceMatcher(None, a, b).ratio()


EVALUATION_POLICY = "sentence-multiset-pc-presence-v2"


def sentence_units(value) -> list[str] | None:
    """Return normalized sentence/fragment units, or None for non-text values.

    Split only at terminal punctuation followed by whitespace. Preserve decimals,
    common abbreviations and initials. Array boundaries delimit fragments too.
    This deterministic English heuristic is not a semantic equivalence model.
    """
    items = value if isinstance(value, list) else [value]
    if not all(isinstance(item, str) for item in items):
        return None
    units = []
    abbreviations = {"e.g.", "i.e.", "dr.", "mr.", "mrs.", "ms.", "prof.",
                     "vs.", "approx.", "no.", "fig.", "sec.", "eq.", "vol."}
    for item in items:
        start = 0
        for boundary in re.finditer(r"[.!?]+[\"'’”)]*\s+", item):
            end = boundary.end()
            before = item[:boundary.start() + 1]
            token = before.split()[-1].lower() if before.split() else ""
            if token in abbreviations or re.fullmatch(r"(?:[a-z]\.)+", token):
                continue
            part = norm_text(item[start:end])
            if part:
                units.append(part)
            start = end
        part = norm_text(item[start:])
        if part:
            units.append(part)
    return units


def text_outcome(pred, gt, threshold=1.0):
    """Match sentence multisets within one field; unmatched predictions imply WV."""
    predicted, expected = sentence_units(pred), sentence_units(gt)
    if predicted is None or expected is None or not predicted or not expected:
        return None
    # Maximum bipartite matching avoids greedy failures with fuzzy comparisons.
    assigned = {}

    def assign(index, visited, reference_units):
        for target, unit in enumerate(reference_units):
            if target in visited or _sim(predicted[index], unit) < threshold:
                continue
            visited.add(target)
            if target not in assigned or assign(assigned[target], visited, reference_units):
                assigned[target] = index
                return True
        return False

    matched = sum(assign(index, set(), expected) for index in range(len(predicted)))
    if matched != len(predicted):
        return "WV"
    return "TP" if matched == len(expected) else "PC"


def values_match(pred, gt, threshold=1.0):
    """Binary match. Strings: normalised (fuzzy if threshold<1). Numbers: equal.
    Text: sentence multiset, independent of array grouping. Non-text lists: multiset."""
    outcome = text_outcome(pred, gt, threshold)
    if outcome is not None:
        return outcome == "TP"
    if isinstance(gt, list) or isinstance(pred, list):
        g = [norm_text(x) for x in (gt if isinstance(gt, list) else [gt]) if not is_empty(x)]
        p = [norm_text(x) for x in (pred if isinstance(pred, list) else [pred]) if not is_empty(x)]
        if len(g) != len(p):
            return False
        rest = list(p)
        for x in g:
            best = max(rest, key=lambda y: _sim(x, y), default=None)
            if best is None or _sim(x, best) < threshold:
                return False
            rest.remove(best)
        return True
    if isinstance(gt, (int, float)) and not isinstance(gt, bool):
        try:
            return math.isclose(float(str(pred).replace(",", ".")), float(gt), rel_tol=1e-6)
        except ValueError:
            return False
    return _sim(norm_text(pred), norm_text(gt)) >= threshold


def flatten(obj, prefix=""):
    """Leaf fields: scalars and lists of scalars are one field; lists of objects are indexed."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(flatten(v, f"{prefix}.{k}" if prefix else k))
    elif isinstance(obj, list) and any(isinstance(x, dict) for x in obj):
        for i, v in enumerate(obj):
            out.update(flatten(v, f"{prefix}[{i}]"))
    else:
        out[prefix] = obj
    return out


def schema_leaves(schema, prefix=""):
    """Leaf paths of a JSON schema (used so that fields missing in GT count as absent)."""
    t = schema.get("type")
    if t == "object" or "properties" in schema:
        out = []
        for k, v in schema.get("properties", {}).items():
            out += schema_leaves(v, f"{prefix}.{k}" if prefix else k)
        return out
    if t == "array" and schema.get("items", {}).get("type") == "object":
        return [prefix]  # empty tables are fields; populated tables use indexed leaves
    return [prefix]


def compare(pred, gt, schema=None, threshold=1.0):
    """Return list of (field, outcome, gt_value, pred_value).

    outcome: TP correct value | TN explicitly empty | FN missing key or missed value | FP hallucinated
             (gt empty, pred filled) | PC correct subset, omissions only | WV wrong value
    """
    fp, fg = flatten(pred or {}), flatten(gt or {})
    keys = set(fg) | set(fp)
    if schema is not None:
        keys |= set(schema_leaves(schema))
    # Do not score a table container in addition to its indexed record cells.
    keys = {key for key in keys if not any(other.startswith(key + "[") for other in keys)}
    rows = []
    for k in sorted(keys):
        g, p = fg.get(k), fp.get(k)
        ge, pe = is_empty(g), is_empty(p)
        if k not in fp:
            o = "FN"
        elif ge and pe:
            o = "TN"
        elif ge:
            o = "FP"
        elif pe:
            o = "FN"
        else:
            o = text_outcome(p, g, threshold)
            if o is None:
                o = "TP" if values_match(p, g, threshold) else "WV"
        rows.append((k, o, g, p))
    return rows


def exact_match(pred, gt):
    """Compare JSON values without coercion, normalization, or list reordering."""
    if type(pred) is not type(gt):
        return False
    if isinstance(gt, dict):
        return pred.keys() == gt.keys() and all(exact_match(pred[key], value) for key, value in gt.items())
    if isinstance(gt, list):
        return len(pred) == len(gt) and all(exact_match(p, g) for p, g in zip(pred, gt))
    return pred == gt


def load_gt(gt_dir, doc_id, section):
    """Match lowercased document and schema names, without document-specific aliases."""
    root = Path(gt_dir)
    # Remove only pipeline naming markers; spelling differences are not corrected.
    source_id = doc_id.lower().removesuffix("__scanned").removeprefix("sds_")
    if root.is_dir():
        matches = [directory for directory in root.iterdir() if directory.is_dir()
                   and directory.name.lower().removeprefix("sds_") == source_id]
        if len(matches) > 1:
            raise ValueError(f"Ambiguous ground-truth directories for {doc_id}: {matches}")
        if matches:
            files = [path for path in matches[0].iterdir() if path.is_file()
                     and path.name.lower() == f"{section}.json".lower()]
            if len(files) > 1:
                raise ValueError(f"Ambiguous ground-truth files for {doc_id}/{section}: {files}")
            if files:
                return json.loads(files[0].read_text(encoding="utf-8"))
    return None


