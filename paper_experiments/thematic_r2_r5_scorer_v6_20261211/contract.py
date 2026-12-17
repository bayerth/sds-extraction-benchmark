"""Finite R04 representation equivalences; no reference/model/source-file access."""
from copy import deepcopy
import re

from paper_experiments.thematic_r2_r4_scorer_v5_20261211 import contract as base
from src.evaluation.normalization import norm_text

ROOT, legacy, previous = base.ROOT, base.legacy, base.previous
REVISION = "thematic-r2-r5-scorer-v6-20261211"
GT_REVISION = "thematic-r2-r5-20261211"
FOUR, SEVEN, THEMES = base.FOUR, base.SEVEN, base.THEMES
NARRATIVE, FIELDS, OWNER_FIELDS = base.NARRATIVE, base.FIELDS, base.OWNER_FIELDS
parent, values, text = base.parent, base.values, base.text
owner, heading_key = base.owner, base.heading_key
code_key, package_key, storage_code = base.code_key, base.package_key, base.storage_code
PPE, STORAGE = base.PPE, base.STORAGE
FIRST_AID, RELEASE, FIRE, GHS = base.FIRST_AID, base.RELEASE, base.FIRE, base.GHS
CONDITION_HEADINGS = base.CONDITION_HEADINGS
generic_exposure_parent, condition_key = base.generic_exposure_parent, base.condition_key
INTRO, possessive_typography = base.INTRO, base.possessive_typography

SYMPTOM_INTRO = "Adverse symptoms may include the following"
ROUTE_LABELS = {
    "Auge": "eye_contact", "Eye contact": "eye_contact",
    "Haut": "skin_contact", "Skin contact": "skin_contact",
    "Atemwege": "inhalation", "Inhalation": "inhalation",
}
ROUTE_HEADINGS = {"eye_contact": "Eye contact", "skin_contact": "Skin contact", "inhalation": "Inhalation"}


def route_label(value):
    # Match complete unnumbered labels only; never strip subsection numbers.
    if not isinstance(value, str) or re.match(r"\s*\d", value):
        return None
    return next((route for label, route in ROUTE_LABELS.items()
                 if heading_key(value) == heading_key(label)), None)


def symptom_rows(item):
    row = deepcopy(item) if isinstance(item, dict) else {"Text": item}
    rows = []
    changed = False
    for value in values(row.get("Text", [])):
        if not isinstance(value, str):
            child = deepcopy(row); child["Text"] = value; rows.append(child)
            continue
        spans = base.label_spans(value, [(label, None) for label in ROUTE_LABELS])
        if not spans:
            child = deepcopy(row); child["Text"] = value; rows.append(child)
            continue
        changed = True
        if value[:spans[0][0]].strip():
            child = deepcopy(row); child["Text"] = value[:spans[0][0]].strip(); rows.append(child)
        for index, (start, end, label) in enumerate(spans):
            stop = spans[index + 1][0] if index + 1 < len(spans) else len(value)
            content = value[end:stop].strip()
            child = deepcopy(row)
            if content:
                child["Text"] = content
                base.base.merge_attribute(child, "Exposure_Route", ROUTE_LABELS[label])
            else:
                child["Text"] = value[start:stop].strip()
            rows.append(child)
    if not changed:
        rows = [row]
    result = []
    for child in rows:
        original_headings = deepcopy(child.get("Source_Headings"))
        routes = [route_label(v) for name in ("Source_Headings", "Context")
                  for v in values(child.get(name, [])) if route_label(v)]
        for route in routes:
            base.base.merge_attribute(child, "Exposure_Route", route)
        # German route headings would otherwise become duplicate residual Context.
        if "Source_Headings" in child:
            child["Source_Headings"] = [ROUTE_HEADINGS[route_label(v)] if route_label(v) else v
                                         for v in values(child["Source_Headings"])]
        if "Context" in child:
            keep = [v for v in values(child["Context"]) if not route_label(v)]
            if keep:
                child["Context"] = keep
            else:
                del child["Context"]
        # Introduce only a sentence boundary after the exact printed qualifier.
        # Its words, including 'may', remain an evaluated content assertion.
        def intro(value):
            if not isinstance(value, str):
                return value
            return re.sub(r"\b" + re.escape(SYMPTOM_INTRO) + r"\s*:\s*(?=\S)",
                          SYMPTOM_INTRO + ". ", value)
        if "Text" in child:
            child["Text"] = [intro(v) for v in child["Text"]] if isinstance(child["Text"], list) else intro(child["Text"])
        projected = base.project({FIRST_AID: {"Symptoms": [child]}}, FIRST_AID)[0][FIRST_AID]["Symptoms"]
        for canonical in projected:
            if original_headings is not None:
                # Preserve raw route labels, while retaining all inherited
                # canonicalization/additions for other labels (e.g. Symptome:).
                headings = values(canonical.get("Source_Headings", []))
                for index, value in enumerate(values(original_headings)):
                    if route_label(value) and index < len(headings) and route_label(headings[index]):
                        headings[index] = value
                canonical["Source_Headings"] = headings
            result.append(canonical)
    return result


def rating_prefix(row):
    row = deepcopy(row)
    if not isinstance(row, dict):
        return row
    if not any(re.search(r"\bNFPA\b", str(v)) for v in values(row.get("Source_Headings", []))):
        return row
    dimensions = [heading_key(v) for v in values(row.get("Rating_Dimension", []))]
    dimensions += [heading_key(v) for v in values(row.get("Source_Headings", []))
                   if heading_key(v) in {"health", "flammability", "instability"}]
    if len(set(dimensions)) != 1 or dimensions[0] not in {"health", "flammability", "instability"}:
        return row
    def strip(value):
        match = re.fullmatch(r"\s*(Health|Flammability|Instability)\s*:\s*([0-4])\s*", value, re.I) if isinstance(value, str) else None
        return match[2] if match and match[1].casefold() == dimensions[0] else value
    if "Text" in row:
        row["Text"] = [strip(v) for v in row["Text"]] if isinstance(row["Text"], list) else strip(row["Text"])
    return row


def project(data, theme):
    if not isinstance(data, dict) or not isinstance(data.get(theme), dict):
        return base.project(data, theme)
    result = deepcopy(data)
    if theme == FIRE and "Fire_Ratings" in result[theme]:
        result[theme]["Fire_Ratings"] = [rating_prefix(row) for row in values(result[theme]["Fire_Ratings"])]
    if theme != FIRST_AID or "Symptoms" not in result[theme]:
        return base.project(result, theme)
    raw = result[theme].pop("Symptoms")
    projected, issues = base.project(result, theme)
    projected[theme]["Symptoms"] = [row for item in values(raw) for row in symptom_rows(item)]
    return projected, issues
