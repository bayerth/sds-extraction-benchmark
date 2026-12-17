"""Deterministic maximum-cardinality, maximum-evidence one-to-one row matching."""
from src.evaluation.normalization import is_empty, values_match

# Hard keys reject contradictions. Context keys distinguish studies but can be
# wrong or missing in a matched row; cell scoring still penalizes these errors.
HARD_KEYS = frozenset(("Substance", "Name", "CAS_Number", "EC_Number", "Endpoint", "Code",
    "Identifier_Type", "Regulation_or_Mode", "Regulatory_System", "Hazard_Class", "Property",
    "Parameter", "Indicator", "Medium", "Regulation_or_Inventory", "Abbreviation", "Label",
    "System", "Category", "Classification", "Organization", "UN_Number_or_ID_Number", "Proper_Shipping_Name"))
CONTEXT_KEYS = frozenset(("Route", "Route_of_Exposure", "Species_or_System", "Organism_or_Species",
    "Test_or_Result_Type", "Exposure_Duration", "Observation_Period", "Conditions", "Method",
    "Jurisdiction", "Authority_or_Standard", "Limit_Type", "Averaging_Period", "Sampling_Time",
    "Population_or_Compartment", "Duration_or_Effect", "Role", "Country_or_Region", "Telephone",
    "Waste_System", "Hazard_Category", "Hazard_Statement_Code"))


def assignment(weights):
    """Hungarian assignment of rows to distinct columns (columns >= rows)."""
    if not weights:
        return []
    n, m = len(weights), len(weights[0])
    u, v, p, way = [0] * (n + 1), [0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minimum, used = [float("inf")] * (m + 1), [False] * (m + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], float("inf"), 0
            for j in range(1, m + 1):
                if not used[j]:
                    cost = -weights[i0 - 1][j - 1] - u[i0] - v[j]
                    if cost < minimum[j]:
                        minimum[j], way[j] = cost, j0
                    if minimum[j] < delta:
                        delta, j1 = minimum[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minimum[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0], j0 = p[j1], j1
            if j0 == 0:
                break
    return sorted((p[j] - 1, j - 1) for j in range(1, m + 1) if p[j])


def align_records(predicted, expected, properties):
    keys = set(properties) | {k for row in [*predicted, *expected] if isinstance(row, dict) for k in row}
    hard, context = keys & HARD_KEYS, keys & CONTEXT_KEYS
    candidates = {}
    for i, truth in enumerate(expected):
        for j, value in enumerate(predicted):
            if not isinstance(truth, dict) or not isinstance(value, dict):
                continue
            shared = {k for k in keys if k in truth and k in value and
                      not is_empty(truth[k]) and not is_empty(value[k])}
            equal = {k for k in shared if values_match(value[k], truth[k])}
            if (shared & hard) - equal:
                continue
            identities = hard | context
            # A matching numerical value alone cannot identify a named study.
            populated_reference_identity = any(k in truth and not is_empty(truth[k]) for k in identities)
            if populated_reference_identity:
                if not equal & identities and not (not hard and len(predicted) == len(expected) == 1):
                    continue
            elif not equal and not (not hard and len(predicted) == len(expected) == 1):
                continue
            score = 1 + 10000 * len(equal & hard) + 100 * len(equal & context) + len(equal - identities)
            candidates[i, j] = score
    # The cardinality bonus dominates every possible sum of evidence scores.
    bonus = (max(candidates.values(), default=0) + 1) * (min(len(predicted), len(expected)) + 1)
    weights = [[bonus + candidates[i, j] if (i, j) in candidates else -bonus
                for j in range(len(predicted))] + [0] * len(expected) for i in range(len(expected))]
    matched = [(i, j) for i, j in assignment(weights) if (i, j) in candidates]
    return matched, {
        "hard_keys": sorted(hard), "context_keys": sorted(context),
        "ambiguous_reference_indices": [i for i in range(len(expected))
            if (scores := [score for (a, _), score in candidates.items() if a == i]) and scores.count(max(scores)) > 1],
    }
