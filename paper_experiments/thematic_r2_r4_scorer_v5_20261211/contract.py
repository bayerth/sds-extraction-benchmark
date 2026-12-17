"""Finite, symmetric source-label projection; no model, document or GT access."""
from copy import deepcopy
import re

from paper_experiments.thematic_r2_r3_scorer_v4_20261211 import contract as base
from src.evaluation.normalization import norm_text, sentence_units

ROOT, legacy, previous = base.ROOT, base.legacy, base.previous
REVISION = "thematic-r2-r4-scorer-v5-20261211"
GT_REVISION = "thematic-r2-r4-20261211"
FOUR, SEVEN, THEMES = base.FOUR, base.SEVEN, base.THEMES
NARRATIVE, FIELDS, OWNER_FIELDS = base.NARRATIVE, base.FIELDS, base.OWNER_FIELDS
parent, values, text = base.parent, base.values, base.text
owner, heading_key = base.owner, base.heading_key
code_key, package_key, storage_code = base.code_key, base.package_key, base.storage_code
PPE, STORAGE = base.PPE, base.STORAGE
CONDITION_HEADINGS = base.CONDITION_HEADINGS
generic_exposure_parent = base.generic_exposure_parent
condition_key = base.condition_key

FIRST_AID = "World_First_Aid_Measures"
RELEASE = "World_Accidental_Release_Measures"
FIRE = "World_Firefighting_Measures"
GHS = "World_GHS_Labeling"
INTRO = "Decomposition products may include the following materials"

# Only whole, printed labels in their own topical fields are recognized.
# Each tuple is (label, optional typed scope). Context remains meaningful.
LABELS = {
    (STORAGE, "Storage_Conditions"): [("Portable Containers", None)],
    (STORAGE, "Handling_and_Storage"): [("Portable Containers", None)],
    (PPE, "Hand_Protection"): [("Suggested protective materials", ("Protection_Detail", "material"))],
    (FIRST_AID, "Symptoms"): [("Symptome", None), ("Gefahren", None)],
    (FIRST_AID, "Treatment"): [("Behandlung", None)],
    (RELEASE, "Cleaning_Up"): [("Für große Mengen", ("Spill_Size", "large")), ("Bei Resten", None)],
    (RELEASE, "Containment"): [("Für große Mengen", ("Spill_Size", "large")), ("Bei Resten", None)],
    (FIRE, "Hazardous_Combustion_Products"): [(INTRO, None)],
}


def category_key(value):
    """Normalize only the finite precaution-category vocabulary, not text."""
    if not isinstance(value, str):
        return value
    key = norm_text(value).casefold()
    aliases = {}
    for category in ("prevention", "response", "storage", "disposal"):
        aliases[category] = category
        aliases[f"precautionary statements - {category}"] = category
    return aliases.get(key, value)


def possessive_typography(value):
    """Normalize acute-accent possessive punctuation; leave scientific primes."""
    return re.sub(r"(?<=[A-Za-z])´(?=s\b)", "'", value) if isinstance(value, str) else value


def metadata_label(value, candidates):
    # No subsection-number stripping here: wrong numbered owners stay distinct.
    key = heading_key(value) if not re.match(r"\s*\d", str(value)) else None
    return next((label for label, _ in candidates if key == heading_key(label)), None)


def append_label(row, label, typed, *, from_text=False):
    """Keep the printed owner, including unknown qualifiers and contradictions."""
    headings = values(row.get("Source_Headings", []))
    if label not in headings:
        row["Source_Headings"] = [*headings, label]
    if typed:
        name, value = typed
        base.merge_attribute(row, name, value)
    # Material is represented by its typed detail; all other labels retain Context.
    if label == "Suggested protective materials":
        return row
    # The inherited projector derives the complete Context from Source_Headings.
    # Existing unknown Context is never erased to force an equivalence.
    if "Context" in row:
        contexts = values(row["Context"])
        if label not in contexts:
            same_family = {heading_key(v) for v, _ in LABELS.get((FIRST_AID, "Symptoms"), [])}
            if label in {"Symptome", "Gefahren"} and any(heading_key(v) in same_family for v in contexts):
                base.merge_attribute(row, "Context", label)
            else:
                row["Context"] = [*contexts, label]
    return row


def normalize_metadata(row, candidates):
    row = deepcopy(row)
    found = []
    for name in ("Source_Headings", "Context"):
        if name not in row:
            continue
        cleaned = []
        for value in values(row[name]):
            label = metadata_label(value, candidates)
            cleaned.append(label or value)
            if label and label not in found:
                found.append(label)
        row[name] = cleaned
    for label in found:
        typed = next(t for candidate, t in candidates if candidate == label)
        append_label(row, label, typed)
    return row


def label_spans(item, candidates):
    """A label starts an item/line or follows a completed sentence."""
    pattern = "|".join(re.escape(label) for label, _ in candidates)
    matches = []
    for match in re.finditer(r"(?P<label>" + pattern + r")\s*:\s*", item, re.I):
        before = item[:match.start()]
        if not before.strip() or before[-1:] == "\n" or before.rstrip().endswith((".", "!", "?")):
            label = next(label for label, _ in candidates if label.casefold() == match["label"].casefold())
            matches.append((match.start(), match.end(), label))
    return matches


def labeled_rows(row, field, theme):
    candidates = LABELS.get((theme, field), [])
    if not candidates:
        return [deepcopy(row)]
    row = normalize_metadata(row, candidates)
    items = values(row.get("Text", []))
    result = []
    # A standalone introductory sentence scopes only following items of this
    # very record. It is not discarded when there is no product/value after it.
    intro_items = (theme == FIRE and field == "Hazardous_Combustion_Products" and
                   len(items) > 1 and isinstance(items[0], str) and
                   norm_text(items[0]) == INTRO and any(isinstance(v, str) and norm_text(v) for v in items[1:]))
    if intro_items:
        child = append_label(deepcopy(row), INTRO, None)
        child["Text"] = items[1:]
        return [child]
    changed = False
    for item in items:
        if not isinstance(item, str):
            child = deepcopy(row); child["Text"] = item; result.append(child)
            continue
        spans = label_spans(item, candidates)
        if not spans:
            child = deepcopy(row); child["Text"] = item; result.append(child)
            continue
        changed = True
        if item[:spans[0][0]].strip():
            child = deepcopy(row); child["Text"] = item[:spans[0][0]].strip(); result.append(child)
        for index, (_, end, label) in enumerate(spans):
            stop = spans[index + 1][0] if index + 1 < len(spans) else len(item)
            value = item[end:stop].strip()
            if not value:
                # Preserve a label with no value as unmatched text, not a fact.
                child = deepcopy(row); child["Text"] = item[spans[index][0]:stop].strip(); result.append(child)
                continue
            child = deepcopy(row)
            typed = next(t for candidate, t in candidates if candidate == label)
            append_label(child, label, typed, from_text=True)
            if theme == RELEASE:
                units = sentence_units(value)
                child["Text"] = units[0]
                result.append(child)
                # Spill-size labels qualify their instruction, not subsequent
                # unheaded disposal advice in the same source paragraph.
                if len(units) > 1:
                    tail = deepcopy(row); tail["Text"] = units[1:]; result.append(tail)
            else:
                child["Text"] = value
                result.append(child)
    return result if changed else [row]


def project(data, theme):
    if not isinstance(data, dict) or not isinstance(data.get(theme), dict):
        return base.project(data, theme)
    result = deepcopy(data)
    body = result[theme]
    if theme == GHS:
        for row in values(body.get("Precautionary_Statements", [])):
            if isinstance(row, dict) and "Category" in row:
                row["Category"] = category_key(row["Category"])
    if theme in NARRATIVE:
        for field, raw in list(body.items()):
            if field not in FIELDS[theme]:
                continue
            rows = []
            for item in raw if isinstance(raw, list) else [raw]:
                row = deepcopy(item) if isinstance(item, dict) else {"Text": item}
                if "Text" in row:
                    row["Text"] = [possessive_typography(v) for v in row["Text"]] if isinstance(row["Text"], list) else possessive_typography(row["Text"])
                rows.extend(labeled_rows(row, field, theme))
            body[field] = rows
    return base.project(result, theme)
