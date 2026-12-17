"""Opt-in thematic R2-r5 v8. Preserve source evidence and original schema checks."""

import re
from functools import lru_cache

from paper_experiments.thematic_r2_r5_scorer_v7_20261212 import scorer as v7

EVALUATION_POLICY = "thematic-r2-r5-scoped-content-v8"
FACT_POLICY = "thematic-r2-r5-scoped-facts-v8"
TITLES = {
    "World_First_Aid_Measures": (4, "firstaidmeasures", "erstehilfemaßnahmen"),
    "World_Firefighting_Measures": (
        5,
        "firefightingmeasures",
        "maßnahmenzurbrandbekämpfung",
    ),
    "World_Accidental_Release_Measures": (
        6,
        "accidentalreleasemeasures",
        "maßnahmenbeiunbeabsichtigterfreisetzung",
    ),
    "World_Handling_and_Storage": (7, "handlingandstorage", "handhabungundlagerung"),
    "World_Personal_Protection_Measures": (
        8,
        "exposurecontrolspersonalprotection",
        "begrenzungundüberwachungderexpositionpersönlicheschutzausrüstungen",
    ),
}


# A bare decimal can be a measurement. Require a known heading rather than
# trying to enumerate every unit, spelling and language that can follow it.
SUBHEADINGS = {
    theme: frozenset(v7.c.heading_key(field) for field in v7.c.FIELDS[theme])
    | v7.c.previous.GENERIC
    for theme in TITLES
}
SUBHEADINGS[v7.c.PPE] |= (
    v7.c.previous.PPE_PARENTS
    | frozenset().union(*v7.c.previous.PPE_FIELD_HEADINGS.values())
    | {
        "exposure controls",
        "begrenzung und überwachung der exposition",
        "full contact",
        "splash contact",
    }
)
SUBHEADING_PREFIXES = {
    theme: tuple(label + " " for label in labels if " " in label)
    for theme, labels in SUBHEADINGS.items()
}


@lru_cache(maxsize=4096)
def heading(value, theme, key="Source_Headings"):
    number, *titles = TITLES[theme]
    text = value.strip()
    if key == "Context" and re.fullmatch(r"[\d.]+", text):
        return value
    if text.lower() == "safety data sheet":
        return None
    match = re.fullmatch(
        rf"(?:(?:section|abschnitt)\s*)?{number}(?!\d)(?:\.[0-9]+)*[.:–-]?(?:\s+(.+))?",
        text,
        re.I,
    )
    if not match:
        return value
    suffix = match[1]
    if not suffix:
        return None
    # In v7 this explicit subsection identifies a separate generic PPE summary.
    if number == 8 and re.fullmatch(
        r"8\.3\.\s+Personal Protective Equipment", text, re.I
    ):
        return value
    parent, sep, child = suffix.partition(" / ")
    if re.sub(r"[\s./:-]", "", parent.lower()) in titles:
        return child if sep else None
    # Explicit section markers and nested outlines are unambiguous. For a
    # single decimal before free text, retain the entire unknown qualifier.
    if re.match(r"^\d+\.\d+\s", text):
        # Combined headings can extend an established multi-word title.
        title = v7.c.heading_key(suffix)
        if title not in SUBHEADINGS[theme] and not title.startswith(
            SUBHEADING_PREFIXES[theme]
        ):
            return value
    if (
        re.match(rf"(?:(?:section|abschnitt)\s*)?{number}\.\d", text, re.I)
        and suffix[0].isalpha()
    ):
        return suffix
    return value


def normalize(data, theme):
    def visit(x):
        if isinstance(x, str):
            if "°" in x:
                x = re.sub(r"(?<=\d)[ \t\u00a0]*°[ \t\u00a0]*([CF])\b", r" °\1", x)
            return re.sub(r"\bcm3\b", "cm³", x) if "cm3" in x else x
        if isinstance(x, list):
            return [visit(v) for v in x]
        if isinstance(x, dict):
            return {k: visit(v) for k, v in x.items()}
        return x

    result = visit(data)
    if (
        theme not in TITLES
        or not isinstance(result, dict)
        or not isinstance(result.get(theme), dict)
    ):
        return result
    for field, items in result[theme].items():
        if field not in v7.c.FIELDS[theme]:
            continue
        for row in items if isinstance(items, list) else [items]:
            if not isinstance(row, dict) or "Text" not in row:
                continue
            for key in ("Source_Headings", "Context"):
                original = row.get(key)
                labels = original if isinstance(original, list) else [original]
                if not labels or not all(isinstance(s, str) for s in labels):
                    continue
                cleaned = [
                    t for s in labels if (t := heading(s, theme, key)) is not None
                ]
                if not cleaned:
                    del row[key]
                else:
                    row[key] = cleaned if isinstance(original, list) else cleaned[0]
            # Only a self-labelled glove material can duplicate its own value.
            labels = row.get("Source_Headings") or []
            label = labels[-1] if isinstance(labels, list) and labels else labels
            if (
                field == "Hand_Protection"
                and isinstance(row.get("Material"), str)
                and row["Material"] == row["Text"]
                and isinstance(label, str)
                and label.strip(" :").lower()
                in {"type of material", "material", "materialtyp", "handschuhmaterial"}
            ):
                del row["Material"]
    return result


def evaluate_fact_based(prediction, reference, policy=FACT_POLICY):
    if policy != FACT_POLICY:
        raise ValueError("Expected v8 fact policy")
    theme = v7.theme_of(reference)
    result = v7.evaluate_fact_based(
        normalize(prediction, theme), normalize(reference, theme)
    )
    return dict(result, fact_based_policy=FACT_POLICY)


def evaluate_fields(
    prediction, reference, schema=None, threshold=1.0, policy=EVALUATION_POLICY
):
    if policy != EVALUATION_POLICY or threshold != 1.0:
        raise ValueError("Expected v8 exact content policy")
    theme = v7.theme_of(reference, schema)
    return v7.evaluate_fields(
        normalize(prediction, theme), normalize(reference, theme), schema
    )


def repair_keys(data, schema):
    """Separate sensitivity only. Refuse collisions and unknown destinations."""
    names = set()

    def gather(x):
        if isinstance(x, dict):
            names.update(x.get("properties", {}))
            for v in x.values():
                gather(v)
        elif isinstance(x, list):
            for v in x:
                gather(v)

    gather(schema)

    def visit(x):
        if isinstance(x, list):
            return [visit(v) for v in x]
        if not isinstance(x, dict):
            return x
        keys = [re.sub(r"\s+", "", k) for k in x]
        keys = [new if new in names else old for new, old in zip(keys, x)]
        if len(set(keys)) != len(keys):
            keys = list(x)
        return {k: visit(v) for k, v in zip(keys, x.values())}

    return visit(data)
