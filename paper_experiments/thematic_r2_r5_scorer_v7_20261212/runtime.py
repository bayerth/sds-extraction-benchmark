"""Opt-in stored-response evaluation; does not change any generation protocol."""
import json
from pathlib import Path

from paper_experiments.thematic_r2_r2_20261211 import runtime as legacy
from paper_experiments.thematic_r2_r5_scorer_v7_20261212 import scorer


def install_evaluation():
    runner = legacy.install()
    if scorer.EVALUATION_POLICY not in runner.EVALUATION_POLICIES:
        runner.EVALUATION_POLICIES = (*runner.EVALUATION_POLICIES, scorer.EVALUATION_POLICY)
    runner.COMPLETE_SOURCE_TABLE_POLICY = scorer.EVALUATION_POLICY
    runner.COMPLETE_SOURCE_TABLE_FACT_POLICY = scorer.FACT_POLICY
    runner.evaluate_fields = scorer.evaluate_fields
    runner.evaluate_fact_based = scorer.evaluate_fact_based
    legacy.run_reporting.evaluate_fields = scorer.evaluate_fields

    def evaluate(settings):
        if settings['evaluation_policy'] != scorer.EVALUATION_POLICY:
            raise ValueError('Select the explicit R2-r5-v7 evaluation policy')
        target = Path(settings['output_dir'])
        if target.exists() and any(target.iterdir()):
            raise ValueError('Use a new empty evaluation directory; historical reports are immutable')
        legacy.NATIVE_EVALUATE(settings)
        for path in target.rglob('summary.json'):
            path.write_text(json.dumps(legacy.strict_json(json.loads(path.read_text())),
                                       ensure_ascii=False, indent=2, allow_nan=False) + '\n')
        (target / 'METRIC_SEMANTICS.txt').write_text(
            'Thematic R2-r5 scoped content/facts v7: only optional Passage metadata fields with JSON null are treated as omitted before scope derivation. '
            'Raw schema validity remains unchanged; Text, literal strings, unexpected keys and nested nulls are untouched. '
            'Inherits v6 finite Symptoms route-label/typed-metadata equivalence, '
            'matching NFPA dimension prefixes with explicit NFPA heading, and complete symptom introductory-label boundaries. '
            'Inherits v5 finite precaution-category and CLP spelling aliases, '
            'acute-accent possessive typography, bounded inline block/material/first-aid/spill labels, '
            'and combustion introductory-label equivalence. Inherits v4 finite topical-heading '
            'and source-heading-number normalization, bounded source-parent field aliases and repeated PPE summaries. '
            'Uses R2-r5 GT: two source-backed residual spill/standalone toxicology-reference row moves, '
            'with all R2-r4 footer/compound corrections and restored source item boundaries retained. '
            'Wrong routes, materials, conditions, source groups and unsupported field moves stay errors. '
            'Fact comparison permits symmetric complete-text-exact partition alignment within the identical narrative field/owner; '
            'reference assertion counts are fixed by the reference, not the model partition. '
            'no partial-content, substring, cross-scope or inferred-content credit. '
            'Primary paragraph/item boundaries remain strict; no fuzzy matching or factual imputation. '
            'No absent-optional TN credit; empty LGK has undefined F1. '
            'Projected EM retains Source_Headings metadata, order and record structure.\n')
    runner.evaluate = evaluate
    return runner

