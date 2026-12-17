"""Opt-in frozen input/code checks and exclusive resume locking for real runs."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@contextmanager
def run_protocol(cfg):
    """Reject disabled/drifted runs before client creation; legacy configs stay opt-out."""
    if cfg.get("run_enabled", True) is not True:
        raise ValueError(cfg.get("disabled_reason", "This run configuration is disabled"))
    if not isinstance(cfg.get("ascii_normalize", True), bool):
        raise ValueError("ascii_normalize must be a YAML boolean")
    from src import sds_workflow as wf
    if cfg.get("null_normalization_policy", wf.NULL_NORMALIZATION_POLICY) != wf.NULL_NORMALIZATION_POLICY:
        raise ValueError("Configured null normalization differs from the current implementation")
    if cfg.get("postprocessing_policy", wf.postprocessing_policy(cfg.get('ascii_normalize', True))) != wf.postprocessing_policy(cfg.get('ascii_normalize', True)):
        raise ValueError("Configured postprocessing policy differs from the current implementation")
    manifest_path = cfg.get("protocol_manifest")
    if not manifest_path:
        yield
        return
    path = ROOT / manifest_path
    expected = path.with_suffix('.sha256').read_text().strip()
    if sha256(path) != expected:
        raise ValueError("Run protocol manifest changed; prepare a new revision")
    manifest = json.loads(path.read_text())
    for name, value in manifest['files'].items():
        if sha256(ROOT / name) != value:
            raise ValueError(f"Frozen real-run file changed: {name}; prepare a new revision/output")
    from src.run_experiments import environment
    if environment()['packages'] != manifest['packages']:
        raise ValueError("Installed real-run package versions changed; prepare a new revision")
    config_path = Path(cfg.get('config_file') or cfg.get('protocol_config', '')).resolve()
    config_name = str(config_path.relative_to(ROOT.resolve()))
    if config_name not in manifest['configs']:
        raise ValueError("Configuration is not bound to this run protocol")
    approved = yaml.safe_load(config_path.read_text())
    for key, value in approved.items():
        if cfg.get(key) != value:
            raise ValueError(f"CLI/config override changes frozen setting {key}; prepare a new revision")
    # Do not let a CLI option add an unbound setting absent from the source YAML.
    for key in ['seed','documents','sections','example_files','models','modes','strategies',
                'structured_output','prompt_layout','reasoning','ascii_normalize','retry','overwrite']:
        if key not in approved and cfg.get(key) not in (None, False, [], {}):
            raise ValueError(f"Unbound real-run setting {key}; prepare a new revision")
    output = Path(cfg['extraction_dir'])
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.run.lock').open('a') as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("This real-run output is already locked by another process") from error
        identity = expected + ':' + sha256(config_path)
        binding = output / '.protocol-sha256'
        try:
            if binding.exists():
                if binding.read_text().strip() != identity:
                    raise ValueError("Output belongs to a different run protocol/configuration")
            else:
                if any(output.rglob('*.json')):
                    raise ValueError("Existing raw outputs have no protocol binding; use a fresh directory")
                binding.write_text(identity + '\n')
            yield
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
