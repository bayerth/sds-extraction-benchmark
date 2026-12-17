"""Opt-in eleven-theme R2 integration; existing run files remain untouched."""
import hashlib
import json
import math
from pathlib import Path

from paper_experiments.thematic_r2_r1_20261211 import runtime_v2 as parent
from paper_experiments.thematic_r2_r2_20261211 import contract, scorer, reporting

ROOT, OUT = contract.ROOT, Path(__file__).resolve().parent
runner, workflow, run_reporting = parent.runner, parent.workflow, parent.run_reporting
PROMPTS = ROOT / 'prompts/thematic/r2-r2'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
_installed = False
NATIVE_EVALUATE = runner.evaluate


def build_prompt(schema, strategy='zero-shot', examples=None, prompt_dir=None,
                 prompt_layout='system-v1', structured_output=False):
    if prompt_dir is None or Path(prompt_dir).resolve() != PROMPTS:
        raise ValueError('Select the coordinated complete R2 prompt directory')
    theme = scorer.theme_of({}, schema)
    if strategy not in ['zero-shot','zero-shot-cot'] or examples or prompt_layout != 'system-v1' or structured_output:
        raise ValueError('Use R2 ZS/ZS-CoT, system-v1 and no examples')
    if theme in contract.FOUR:
        # Preserve these exact system messages, including the previous CoT suffix.
        return parent.build_prompt(schema, strategy, examples, ROOT/'prompts/thematic/r2-r1', prompt_layout, structured_output)
    if schema.get('schema_revision') != contract.REVISION:
        raise ValueError('Wrong additional-theme schema revision')
    prompt = (PROMPTS/'base_additional_template.txt').read_text()
    prompt = prompt.replace('{schema}', json.dumps(schema, ensure_ascii=False, indent=2))
    prompt = prompt.replace('{profile}', (PROMPTS/(theme+'.txt')).read_text().strip())
    if strategy == 'zero-shot-cot':
        prompt += '\n\n' + (OUT/'zero-shot-cot.txt').read_text().strip()
    return prompt


def strict_json(value):
    if isinstance(value, dict):
        return {key: strict_json(child) for key, child in value.items()}
    if isinstance(value, list):
        return [strict_json(child) for child in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def install():
    global _installed
    if _installed:
        return runner
    runner.EVALUATION_POLICIES = (*runner.EVALUATION_POLICIES, scorer.EVALUATION_POLICY)
    runner.COMPLETE_SOURCE_TABLE_POLICY = scorer.EVALUATION_POLICY
    runner.COMPLETE_SOURCE_TABLE_FACT_POLICY = scorer.FACT_POLICY
    runner.evaluate_fields = scorer.evaluate_fields
    runner.evaluate_fact_based = scorer.evaluate_fact_based
    run_reporting.evaluate_fields = scorer.evaluate_fields
    workflow.build_prompt = build_prompt
    runner.write_comparison = reporting.write_comparison
    runner.write_runs_markdown = reporting.write_runs_markdown
    def evaluate(settings):
        NATIVE_EVALUATE(settings)
        target = Path(settings['output_dir'])
        # Empty-reference/empty-prediction LGK has undefined F1, not a fabricated
        # perfect content score. JSON represents that missing rate as null.
        for path in target.rglob('summary.json'):
            path.write_text(json.dumps(strict_json(json.loads(path.read_text())), ensure_ascii=False, indent=2, allow_nan=False)+'\n')
        (target/'METRIC_SEMANTICS.txt').write_text('Complete thematic R2: scoped exact content/fact units; no absent-optional TN credit. Four themes delegate unchanged to R2-r1 scorer v2. Seven themes preserve narrative/label/package/assignment ownership. Empty LGK has undefined content F1 and separately reported EM.\n')
    runner.evaluate = evaluate
    _installed = True
    return runner


def verify():
    manifest_path = OUT/'manifest.json'
    if sha(manifest_path) != (OUT/'manifest.sha256').read_text().strip():
        raise ValueError('Complete R2 release manifest changed')
    manifest = json.loads(manifest_path.read_text())
    for name, digest in manifest['files'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('Frozen file changed: '+name)
    if runner.environment()['packages'] != manifest['packages']:
        raise ValueError('Installed package versions changed; prepare a new revision')
    return manifest
