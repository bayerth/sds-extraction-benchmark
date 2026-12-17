"""Opt-in R4 runtime: source-owned references, prompts and versioned scoring.

Use the existing CLI through this entry point with an explicit R4 configuration.
Importing this module never creates a client or performs inference.
"""
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from src import run_experiments as runner, run_reporting
from src import sds_workflow as workflow
from src.evaluation.source_review_r4 import (
    EVALUATION_POLICY, FACT_POLICY, evaluate_fields, evaluate_fact_based,
)

_BaseExtractor = workflow.SDSExtractor
_installed = False


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def selected_profile(prompt_dir, section, strategy):
    profiles = json.loads((Path(prompt_dir) / 'section_profiles.json').read_text())
    profile = profiles[section]
    if strategy in ('single-shot-de', 'few-fix-shot'):
        return profile[:1]
    if strategy == 'single-shot-en':
        return profile[1:]
    return profile


class SourceReviewExtractor(_BaseExtractor):
    def __init__(self, *args, **kwargs):
        if kwargs.get('ascii_normalize', True):
            raise ValueError('R4 requires ascii_normalize: false')
        super().__init__(*args, **kwargs)

    def _few_shot_examples(self, section, target_pdf, logger):
        metadata = json.loads((self.prompt_dir / 'few-shot/source_excerpts.json').read_text())
        examples = []
        self.example_sources = []
        identity = lambda value: Path(value).stem.lower().removeprefix('sds_').removesuffix('__scanned')
        excluded = {identity(target_pdf), *(identity(value) for value in self.exclude_example_docs)}
        for entry in selected_profile(self.prompt_dir, section, self.strategy):
            name = entry['filename']
            if identity(name) in excluded:
                raise ValueError('Example overlaps an evaluation target: ' + name)
            record = next(row for row in metadata if row['filename'] == name and row['section'] == section)
            pdf = self.prompt_dir / 'few-shot/sds' / name
            excerpt = self.prompt_dir / record['excerpt']
            ref = self.prompt_dir / 'few-shot/ground_truth' / Path(name).stem.removeprefix('SDS_') / (section + '.json')
            for path, key in [(pdf, 'pdf_sha256'), (excerpt, 'excerpt_sha256'), (ref, 'ground_truth_sha256')]:
                if sha(path) != record[key]:
                    raise ValueError('Example provenance changed: ' + str(path))
            gt = json.loads(ref.read_text())
            if workflow.validate(gt, workflow.load_schema(section, self.schema_dir)):
                raise ValueError('Invalid R4 example: ' + str(ref))
            source = (f'EXAMPLE DOCUMENT: {name}\nEXAMPLE SECTION: {section}\n'
                      f'BEGIN EXAMPLE SOURCE\n{excerpt.read_text().strip()}\nEND EXAMPLE SOURCE')
            examples.append((name, source, json.dumps(gt, ensure_ascii=False)))
            self.example_sources.append(dict(filename=name, section=section,
                input_scope='verified_section_boundaries', source_pages=record['source_pages'],
                pdf_sha256=record['pdf_sha256'], ground_truth_sha256=record['ground_truth_sha256'],
                source_excerpt_sha256=record['excerpt_sha256']))
        return examples

    def prepare_section_request(self, pdf_path, section, logger=None):
        prepared = super().prepare_section_request(pdf_path, section, logger)
        if prepared['schema'].get('schema_revision') != 'v3-r4':
            raise ValueError('R4 runtime requires v3-r4 schemas')
        identity = f'TARGET DOCUMENT: {Path(pdf_path).name}\nTARGET SECTION: {section}'
        reminder = identity + '\nThe examples have ended. Extract only this target section. Return one JSON object.'
        if self.mode in workflow.TEXT_MODES:
            prepared['user_message'] = f'{identity}\nBEGIN TARGET SDS\n{prepared["user_message"]}\nEND TARGET SDS\n\n{reminder}'
        else:
            prepared['user_message'] = identity + '\nThe attached pages belong to this TARGET document.'
            prepared['trailing_text'] += '\n' + reminder
        prepared['task'] += '\n' + reminder
        return prepared


def _check_config(cfg):
    if cfg.get('evaluation_policy') != EVALUATION_POLICY or cfg.get('ascii_normalize') is not False:
        raise ValueError('R4 requires its evaluation policy and ascii_normalize: false')
    expected = {'schema_dir': ROOT / 'schemas_sections_v3-r4/all-sections',
                'prompt_dir': ROOT / 'prompts/v3-r4/all-sections'}
    for key, path in expected.items():
        if Path(cfg[key]).resolve() != path:
            raise ValueError('Unexpected R4 ' + key)
    gt = Path(cfg['ground_truth_dir']).resolve()
    if gt not in (ROOT / 'ground_truth_v3-r4', ROOT / 'ground_truth_v3-r4/additional'):
        raise ValueError('R4 requires the version-owned GT root')
    if cfg.get('overwrite'):
        raise ValueError('R4 continuation preserves existing responses; use a new directory')
    # Reject historical roots even when no response has been loaded yet.
    old = json.loads((ROOT / 'paper_experiments/r3_implementation_20261208/protected_before.json').read_text())
    files = old.get('files', old) if isinstance(old, dict) else old
    for key in ('extraction_dir', 'output_dir'):
        dest = Path(cfg[key]).resolve()
        if dest == ROOT or any((ROOT / name).resolve().is_relative_to(dest) for name in files):
            raise ValueError('R4 output would overlap historical artifacts: ' + str(dest))
    release = ROOT / 'paper_experiments/r3_implementation_20261208/release_manifest.json'
    if not release.is_file() or sha(release) != release.with_suffix('.sha256').read_text().strip():
        raise ValueError('R4 release manifest is missing or changed')
    for name, checksum in json.loads(release.read_text())['files'].items():
        if sha(ROOT / name) != checksum:
            raise ValueError('R4 frozen release input changed: ' + name)
    return sha(release)


def _bind_extraction(cfg, release_sha):
    """Resume only the same R4 input/config identity in an isolated output root."""
    ignored = {'retry', 'retry_api_failures_only', 'dry_run', 'output_dir', 'extraction_dir',
               'config_file', 'log_level', 'sleep_between_calls'}
    identity = {key: value for key, value in cfg.items() if key not in ignored}
    source_files = {str(pdf): sha(pdf) for pdf in runner.documents(cfg)}
    contract = dict(revision='v3-r4', release_sha256=release_sha, config=identity, pdf_sha256=source_files)
    payload = json.dumps(contract, ensure_ascii=False, sort_keys=True, indent=2, default=str)+'\n'
    root = Path(cfg['extraction_dir']); binding = root / '.r4-inputs.json'
    if binding.exists():
        if binding.read_text() != payload:
            raise ValueError('Stored R4 inputs/config differ; use a new extraction directory')
    elif root.exists() and any(root.iterdir()):
        raise ValueError('Unbound nonempty extraction directory; preserve it and select a new R4 root')
    elif not cfg.get('dry_run'):
        root.mkdir(parents=True, exist_ok=True)
        with binding.open('x') as stream:
            stream.write(payload)


def install():
    """Install isolated policies and section-aware routing in this process only."""
    global _installed
    if _installed:
        return runner
    _installed = True
    runner.COMPLETE_SOURCE_TABLE_POLICY = EVALUATION_POLICY
    runner.COMPLETE_SOURCE_TABLE_FACT_POLICY = FACT_POLICY
    runner.EVALUATION_POLICIES = tuple(dict.fromkeys((*runner.EVALUATION_POLICIES, EVALUATION_POLICY)))
    runner.evaluate_fields = evaluate_fields
    runner.evaluate_fact_based = evaluate_fact_based
    run_reporting.evaluate_fields = evaluate_fields
    workflow.SDSExtractor = SourceReviewExtractor
    original_run, original_evaluate = runner.run, runner.evaluate

    def run_r4(cfg):
        release_sha = _check_config(cfg)
        _bind_extraction(cfg, release_sha)
        return original_run(cfg)

    def evaluate_r4(cfg):
        _check_config(cfg)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        output = Path(cfg['output_dir']) / stamp
        sections = cfg.get('sections') or workflow.available_sections(cfg['schema_dir'])
        combined = {'runs.csv': [], 'fact_based_runs.csv': []}
        original_examples = workflow.strategy_example_files
        for section in sections:
            def section_examples(strategy, prompt_dir=workflow.PROMPT_DIR, example_files=None):
                strategy = workflow.STRATEGY_ALIASES.get(strategy, strategy)
                part = cfg.get('fixed_example_section') if strategy == 'few-fix-shot' else section
                if strategy in workflow.EXAMPLE_STRATEGIES:
                    return [entry['filename'] for entry in selected_profile(cfg['prompt_dir'], part, strategy)]
                return original_examples(strategy, prompt_dir, example_files)
            with patch.object(workflow, 'strategy_example_files', section_examples):
                original_evaluate({**cfg, 'sections': [section], 'output_dir': str(output / section[:2])})
            for name in combined:
                path = output / section[:2] / name
                if path.exists():
                    with path.open(newline='') as stream:
                        combined[name].extend(csv.DictReader(stream))
        for name, rows in combined.items():
            if rows:
                columns = list(dict.fromkeys(key for row in rows for key in row))
                with (output / name).open('w', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=columns)
                    writer.writeheader(); writer.writerows(rows)
        return output

    runner.run, runner.evaluate = run_r4, evaluate_r4
    return runner


if __name__ == '__main__':
    install().main()
