"""Symmetric optional-null metadata handling before inherited scope derivation."""
from copy import deepcopy

from paper_experiments.thematic_r2_r5_scorer_v6_20261211 import contract as base

ROOT, legacy, previous = base.ROOT, base.legacy, base.previous
REVISION = "thematic-r2-r5-scorer-v7-20261212"
GT_REVISION = base.GT_REVISION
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
SYMPTOM_INTRO, ROUTE_LABELS = base.SYMPTOM_INTRO, base.ROUTE_LABELS

# These ten keys are optional in each frozen narrative Passage definition.
# Required Text, unexpected keys, content fields and nested containers are excluded.
OPTIONAL_METADATA = frozenset((*OWNER_FIELDS, "Source_Headings"))


def optional_null_metadata(data, theme):
    """Remove only whole optional metadata values that are exactly JSON null.

    No schema, reference, source document or model ID is consulted. This pure
    projection is applied identically to predictions and references. Schema
    validity remains a separate check on the original, unmodified answer.
    """
    result = deepcopy(data)
    if not isinstance(result, dict) or theme not in NARRATIVE:
        return result
    body = result.get(theme)
    if not isinstance(body, dict):
        return result
    for field in sorted(FIELDS[theme]):
        if field not in body:
            continue
        raw = body[field]
        for row in raw if isinstance(raw, list) else [raw]:
            if isinstance(row, dict):
                for key in OPTIONAL_METADATA:
                    if key in row and row[key] is None:
                        del row[key]
    return result


def project(data, theme):
    return base.project(optional_null_metadata(data, theme), theme)
