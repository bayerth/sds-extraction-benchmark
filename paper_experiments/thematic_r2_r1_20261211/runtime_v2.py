"""Opt-in thematic R2-r1 native runner integration; no shared source-file edits."""
from pathlib import Path
import hashlib
import json
import sys
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(OUT), str(ROOT)]
from paper_experiments.thematic_r2_r1_20261211 import contract_v2 as contract, scorer_v2 as scorer
from src import run_experiments as runner, run_reporting, sds_workflow as workflow

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
_installed = False
NATIVE_EVALUATE = runner.evaluate


def verify(contract_only=False):
    path = OUT / ('contract_v2_manifest.json' if contract_only else 'manifest.json')
    if sha(path) != path.with_suffix('.sha256').read_text().strip():
        raise ValueError('Thematic R2 manifest changed')
    manifest = json.loads(path.read_text())
    for name, digest in manifest['files'].items():
        if not (ROOT / name).is_file() or sha(ROOT / name) != digest:
            raise ValueError('Frozen thematic R2-r1 file changed: ' + name)
    if not contract_only and runner.environment()['packages'] != manifest['packages']:
        raise ValueError('Package versions changed; prepare a new revision')
    return manifest


def build_prompt(schema, strategy='zero-shot', examples=None, prompt_dir=None,
                 prompt_layout='system-v1', structured_output=False):
    if schema.get('schema_revision') != contract.REVISION or Path(prompt_dir).resolve() != ROOT / 'prompts/thematic/r2-r1':
        raise ValueError('Only the coordinated thematic R2-r1 prompt/schema revision is supported')
    if strategy not in ['zero-shot', 'zero-shot-cot'] or examples or prompt_layout != 'system-v1' or structured_output:
        raise ValueError('Use thematic R2-r1 ZS/ZS-CoT, system-v1 and no examples')
    prompt = (ROOT / 'prompts/thematic/r2-r1/base_template.txt').read_text().replace('{schema}', json.dumps(schema, ensure_ascii=False, indent=2))
    if strategy == 'zero-shot-cot':
        prompt += '\n\n' + (OUT / 'zero-shot-cot.txt').read_text().strip()
    return prompt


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
    def evaluate(settings):
        NATIVE_EVALUATE(settings)
        target = Path(settings['output_dir'])
        target.mkdir(parents=True, exist_ok=True)
        (target / 'METRIC_SEMANTICS.txt').write_text('Thematic R2-r1: f1/accuracy count scoped content units, not historical field counts. No absent-optional TN credit. section_exact_matches is projected JSON EM; raw schema validity is separate. See the frozen CONTRACT.md.\n')
    runner.evaluate = evaluate
    _installed = True
    return runner


if __name__ == '__main__':
    raise SystemExit('Use the versioned run.py launcher')
