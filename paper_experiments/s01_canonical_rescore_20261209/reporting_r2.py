"""Versioned reporting fix; canonical S01 content/fact scoring is unchanged."""
from src import run_reporting as reporting

REPORTING_REVISION = 's01-canonical-reporting-r2-20261209'
ADDITIVE_DIAGNOSTICS = (
    'metadata_role_errors', 'outline_tp', 'outline_fp', 'outline_fn',
    'outline_exact_match', 'contract_error_count',
)
_installed = False


def install():
    """Install only in the evaluation process, without editing frozen source files."""
    global _installed
    if _installed:
        return reporting
    original_empty = reporting._empty_statistics
    original_fields = reporting._field_statistics
    original_diagnostics = reporting.diagnostic_metrics

    def empty_statistics():
        return {**original_empty(), **dict.fromkeys(ADDITIVE_DIAGNOSTICS, 0)}

    def field_statistics(*args, **kwargs):
        values = original_fields(*args, **kwargs)
        # A ratio must be recomputed from pooled counts, never summed.
        values.pop('outline_f1', None)
        return values

    def diagnostic_metrics(counts):
        values = original_diagnostics(counts)
        values.update({name: counts.get(name, 0) for name in ADDITIVE_DIAGNOSTICS})
        tp, fp, fn = (values['outline_' + name] for name in ['tp', 'fp', 'fn'])
        values['outline_f1'] = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
        return values

    reporting._empty_statistics = empty_statistics
    reporting._field_statistics = field_statistics
    reporting.diagnostic_metrics = diagnostic_metrics
    _installed = True
    return reporting
