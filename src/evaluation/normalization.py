"""Conservative lexical normalization; no chemical or unit equivalence inference."""
from collections import Counter
from decimal import Decimal
import re
import unicodedata

NORMALIZATION_POLICY = "conservative-label-typography-v1"

# Only a standalone separator before an alphabetic square-bracket annotation.
# No bond/range/number/unit tokens are removed or converted (e.g. C-[NH4+]).
_LABEL_SEPARATOR = re.compile(r"(?<!\S)-\s*(\[([^\[\]]+)\])(?=$|[\s,;:.!?])")


def _label_separator(match):
    # isalpha also excludes superscript numbers, charges and formula punctuation.
    words = match.group(2).split(" ")
    return "- " + match.group(1) if all(word.isalpha() for word in words) else match.group(0)


def norm_text(value):
    # Case can distinguish units (mg/Mg, mM/mm); never lowercase scientific text.
    text = unicodedata.normalize("NFC", str(value))
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"',
                                         "−": "-", "–": "-", "≤": "<=", "≥": ">=", "µ": "μ"}))
    text = re.sub(r"\s+", " ", text).strip()
    while len(text) > 1 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    text = re.sub(r"\s*([,;:/()])\s*", r"\1", text)
    text = _LABEL_SEPARATOR.sub(_label_separator, text)
    return text.rstrip(" .;:!?")


def is_empty(value):
    # Only explicit JSON absence is accepted; strings such as N/A can be facts.
    return value is None or value == []


def sentence_units(value):
    items = value if isinstance(value, list) else [value]
    if not all(isinstance(item, str) for item in items):
        return None
    units = []
    abbreviations = {"e.g.", "i.e.", "dr.", "mr.", "mrs.", "ms.", "prof.", "vs.",
                     "approx.", "no.", "fig.", "sec.", "eq.", "vol."}
    for item in items:
        start = 0
        for boundary in re.finditer(r"[.!?]+[\"'’”)]*\s+", item):
            before = item[:boundary.start() + 1]
            token = before.split()[-1].lower() if before.split() else ""
            if token in abbreviations or re.fullmatch(r"(?:[a-z]\.)+", token):
                continue
            part = norm_text(item[start:boundary.end()])
            if part:
                units.append(part)
            start = boundary.end()
        part = norm_text(item[start:])
        if part:
            units.append(part)
    return units


def exact_match(pred, gt):
    """Ordered normalized sentence sequences; object key order is immaterial."""
    if is_empty(pred) or is_empty(gt):
        return type(pred) is type(gt) and pred == gt
    p, g = sentence_units(pred), sentence_units(gt)
    if p is not None and g is not None:
        return p == g if p or g else type(pred) is type(gt) and pred == gt
    if type(pred) is not type(gt):
        return False
    if isinstance(gt, dict):
        return pred.keys() == gt.keys() and all(exact_match(pred[k], v) for k, v in gt.items())
    if isinstance(gt, list):
        return len(pred) == len(gt) and all(exact_match(p, g) for p, g in zip(pred, gt))
    return pred == gt


def content_units(value):
    """Nonempty sentence/scalar units, counted within their original field only."""
    if is_empty(value):
        return Counter()
    units = sentence_units(value)
    if units is not None:
        return Counter(units)
    if isinstance(value, list):
        return sum((content_units(v) for v in value), Counter())
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return Counter({("number", str(Decimal(str(value)).normalize())): 1})
    return Counter({(type(value).__name__, str(value)): 1})


def text_outcome(pred, gt, threshold=1.0):
    if threshold != 1.0:
        raise ValueError("Record-aligned evaluation requires match_threshold=1.0; use the legacy policy for fuzzy matching")
    p, g = sentence_units(pred), sentence_units(gt)
    if p is None or g is None or not p or not g:
        return None
    predicted, expected = Counter(p), Counter(g)
    if predicted - expected:
        return "WV"
    return "PC" if expected - predicted else "TP"


def values_match(pred, gt, threshold=1.0):
    outcome = text_outcome(pred, gt, threshold)
    if outcome is not None:
        return outcome == "TP"
    if isinstance(pred, bool) or isinstance(gt, bool):
        return type(pred) is type(gt) and pred == gt
    if isinstance(pred, (int, float)) and isinstance(gt, (int, float)):
        return pred == gt
    if isinstance(pred, list) and isinstance(gt, list):
        return content_units(pred) == content_units(gt)
    return type(pred) is type(gt) and pred == gt
