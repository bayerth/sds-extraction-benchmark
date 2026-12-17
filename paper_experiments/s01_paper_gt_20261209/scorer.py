"""Section 01 field scoring with an availability tie-breaker for emergency contacts."""
from collections import defaultdict
from importlib.util import module_from_spec, spec_from_file_location

from paper_experiments.s01_coverage_rescore_20261209 import scorer as coverage

SECTION = coverage.SECTION
REVISION = coverage.REVISION
EVALUATION_POLICY = "record-aligned-s01-canonical-content-v3-availability"
FACT_POLICY = "s01-canonical-scoped-facts-v3-availability"


def available_contacts(rows, matched):
    """Index unmatched rows by their printed service context and service hours."""
    groups = defaultdict(list)
    for index, row in enumerate(rows):
        if index in matched:
            continue
        fields = ("Organization", "Context_Label", "Restrictions", "Coverage", "Availability")
        values = tuple(row.get(field, "") for field in fields)
        if all(isinstance(value, str) for value in values):
            identity = tuple(coverage.engine.key(value) for value in values)
            if identity[-1]:
                groups[identity].append(index)
    return groups


def align(field, predictions, references):
    pairs = coverage.align(field, predictions, references)
    if field != "Emergency_Contacts" or len(pairs) == min(len(predictions), len(references)):
        return pairs
    expected = available_contacts(references, {i for i, _ in pairs})
    actual = available_contacts(predictions, {j for _, j in pairs})
    for identity in expected.keys() & actual.keys():
        if len(expected[identity]) == len(actual[identity]) == 1:
            pairs.append((expected[identity][0], actual[identity][0]))
    return sorted(pairs)


# Use a private engine instance so archived policies stay reproducible in-process.
spec = spec_from_file_location("_canonical_s01_availability_engine", coverage.engine.__file__)
engine = module_from_spec(spec)
spec.loader.exec_module(engine)
engine.align = align
engine.EVALUATION_POLICY = EVALUATION_POLICY
engine.FACT_POLICY = FACT_POLICY
contract_errors = engine.contract_errors


def evaluate_fields(prediction, reference, schema=None, threshold=1.0, policy=EVALUATION_POLICY):
    return engine.evaluate_fields(prediction, reference, schema, threshold, policy)


def evaluate_fact_based(prediction, reference, policy=FACT_POLICY):
    return engine.evaluate_fact_based(prediction, reference, policy)
