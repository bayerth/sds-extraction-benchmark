"""Section 01 canonical scorer with coverage-aware emergency-contact alignment."""
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

# The previous experiment pins the scorer file by hash. Give the revised policy
# its own module instance so both editions can evaluate the same answer in-process.
source = Path(__file__).resolve().parents[1] / "s01_canonical_check_20261209/scorer.py"
spec = spec_from_file_location("_canonical_s01_coverage_engine", source)
engine = module_from_spec(spec)
spec.loader.exec_module(engine)
SECTION = engine.SECTION
REVISION = engine.REVISION
contract_errors = engine.contract_errors
legacy_align = engine.align
EVALUATION_POLICY = "record-aligned-s01-canonical-content-v2-coverage"
FACT_POLICY = "s01-canonical-scoped-facts-v2-coverage"


def regional_identity(row):
    """Only printed string qualifiers can identify a service and region."""
    fields = ("Organization", "Context_Label", "Restrictions", "Coverage")
    values = tuple(row.get(field, "") for field in fields)
    if not all(isinstance(value, str) for value in values):
        return None
    organization, label, restrictions, region = map(engine.key, values)
    return (organization, label, restrictions, region) if region else None


def regional_match(left, right):
    if left is None or right is None or left[1:] != right[1:]:
        return False
    # A missing organization is still scored as missing. An identical service
    # label can establish ownership, whereas conflicting named owners cannot.
    return left[0] == right[0] or (bool(left[1]) and not (left[0] and right[0]))


def align(field, predictions, references):
    previous = legacy_align(field, predictions, references)
    if field != "Emergency_Contacts":
        return previous

    predicted_ids = [regional_identity(row) for row in predictions]
    reference_ids = [regional_identity(row) for row in references]
    candidates = [(i, j) for i, reference in enumerate(reference_ids)
                  for j, prediction in enumerate(predicted_ids)
                  if regional_match(prediction, reference)]
    reference_counts = Counter(i for i, _ in candidates)
    prediction_counts = Counter(j for _, j in candidates)
    regional = [(i, j) for i, j in candidates
                if reference_counts[i] == 1 and prediction_counts[j] == 1]
    used_references = {i for i, _ in regional}
    used_predictions = {j for _, j in regional}
    return sorted(regional + [(i, j) for i, j in previous
                              if i not in used_references and j not in used_predictions])


engine.align = align
engine.EVALUATION_POLICY = EVALUATION_POLICY
engine.FACT_POLICY = FACT_POLICY


def evaluate_fields(prediction, reference, schema=None, threshold=1.0, policy=EVALUATION_POLICY):
    return engine.evaluate_fields(prediction, reference, schema, threshold, policy)


def evaluate_fact_based(prediction, reference, policy=FACT_POLICY):
    return engine.evaluate_fact_based(prediction, reference, policy)
