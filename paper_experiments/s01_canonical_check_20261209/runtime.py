"""Opt-in native run_experiments adapter for the isolated canonical S01 pilot."""
from datetime import datetime,timezone
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(OUT))
from src import run_experiments as runner,run_reporting,sds_workflow as workflow
from src import run_experiments_r4 as shared
from scorer import SECTION,REVISION,EVALUATION_POLICY,FACT_POLICY,evaluate_fields,evaluate_fact_based,contract_errors

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
BASE_VALIDATOR=workflow.validate
_installed=False

def validate(data,schema):
    errors=BASE_VALIDATOR(data,schema)
    if schema.get('schema_revision')==REVISION:errors+=contract_errors(data)
    return errors

class CanonicalExtractor(shared.SourceReviewExtractor):
    def prepare_section_request(self,pdf_path,section,logger=None):
        prepared=shared._BaseExtractor.prepare_section_request(self,pdf_path,section,logger)
        if section!=SECTION or prepared['schema'].get('schema_revision')!=REVISION:raise ValueError('This pilot supports only its coordinated S01 contract')
        identity=f'TARGET DOCUMENT: {Path(pdf_path).name}\nTARGET SECTION: {section}'
        reminder=identity+'\nThe examples have ended. Extract only this target section. Return one JSON object.'
        if self.mode in workflow.TEXT_MODES:prepared['user_message']=f'{identity}\nBEGIN TARGET SDS\n{prepared["user_message"]}\nEND TARGET SDS\n\n{reminder}'
        else:prepared['user_message']=identity+'\nThe attached pages belong to this TARGET document.';prepared['trailing_text']+='\n'+reminder
        prepared['task']+='\n'+reminder
        return prepared

def check_release():
    p=OUT/'manifest.json'
    if not p.is_file() or sha(p)!=p.with_suffix('.sha256').read_text().strip():raise ValueError('S01 release manifest missing or changed')
    manifest=json.loads(p.read_text())
    if runner.environment()['packages']!=manifest['packages']:raise ValueError('S01 package versions differ; create a new experiment revision')
    for name,value in manifest['files'].items():
        if not (ROOT/name).is_file() or sha(ROOT/name)!=value:raise ValueError('Frozen S01 input/code changed: '+name)
    for name,value in manifest['dependencies'].items():
        p=ROOT/name
        if sha(p)!=value:raise ValueError('Historical dependency manifest changed: '+name)
        for n,s in json.loads(p.read_text())['files'].items():
            if not (ROOT/n).is_file() or sha(ROOT/n)!=s:raise ValueError('Historical dependency input changed: '+n)
    return sha(OUT/'manifest.json')

def check_config(cfg):
    release=check_release();plan=json.loads((OUT/'plan.json').read_text())
    matches=[]
    for case in plan['cases']:
        frozen=runner.load_config(ROOT/case['config'])
        if cfg.get('documents')==frozen['documents'] and cfg.get('models')==frozen['models']:matches.append((case,frozen))
    if len(matches)!=1:raise ValueError('Use one of the four frozen S01 model/document configurations')
    case,frozen=matches[0]
    paths={'sds_dir','ground_truth_dir','schema_dir','prompt_dir','sds_example_dir','ground_truth_example_dir','text_cache_dir','example_dir','extraction_dir'}
    for name,value in frozen.items():
        actual=cfg.get(name)
        if name=='output_dir':
            if not Path(actual).resolve().is_relative_to((ROOT/value).resolve()):raise ValueError('Unexpected S01 report root')
        elif name in paths:
            if Path(actual).resolve()!=(ROOT/value).resolve():raise ValueError('S01 input/output path override: '+name)
        elif name=='dry_run':continue
        elif actual!=value:raise ValueError('Frozen S01 setting differs: '+name)
    if cfg.get('retry') or cfg.get('overwrite') or not cfg.get('retry_api_failures_only'):raise ValueError('S01 permits only API-failures-only continuation')
    return release

def bind(cfg,release):
    ignored={'config_file','dry_run','retry_api_failures_only','log_level','output_dir','extraction_dir'}
    payload=json.dumps(dict(revision=REVISION,release_sha256=release,config={k:v for k,v in cfg.items() if k not in ignored},pdfs={str(p):sha(p) for p in runner.documents(cfg)}),sort_keys=True,ensure_ascii=False,indent=2,default=str)+'\n'
    root=Path(cfg['extraction_dir']);path=root/'.s01-inputs.json'
    if path.exists():
        if path.read_text()!=payload:raise ValueError('Stored S01 input/config identity differs; use a new revision/root')
    elif root.exists() and any(root.iterdir()):raise ValueError('Unbound nonempty S01 raw directory; preserve it')
    elif not cfg.get('dry_run'):
        root.mkdir(parents=True,exist_ok=True)
        with path.open('x') as stream:stream.write(payload)

def install():
    global _installed
    if _installed:return runner
    _installed=True
    runner.COMPLETE_SOURCE_TABLE_POLICY=EVALUATION_POLICY;runner.COMPLETE_SOURCE_TABLE_FACT_POLICY=FACT_POLICY
    runner.EVALUATION_POLICIES=tuple(dict.fromkeys((*runner.EVALUATION_POLICIES,EVALUATION_POLICY)))
    runner.evaluate_fields=evaluate_fields;runner.evaluate_fact_based=evaluate_fact_based;run_reporting.evaluate_fields=evaluate_fields
    workflow.validate=validate;workflow.SDSExtractor=CanonicalExtractor
    original_run,original_evaluate=runner.run,runner.evaluate
    def run(cfg):
        release=check_config(cfg);bind(cfg,release);return original_run(cfg)
    def evaluate(cfg):
        check_config(cfg)
        target=Path(cfg['output_dir'])/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        target.mkdir(parents=True,exist_ok=False)
        original_evaluate({**cfg,'output_dir':str(target)})
        (target/'METRIC_SEMANTICS.txt').write_text('S01 canonical pilot: native accuracy/F1 count scoped source-content units, not historical field accuracy. Companion facts stay inside matched entity+field. Outline fidelity, metadata role errors, semantic pointer validation, JSON schema validity and whole-JSON EM are separate. API/missing requests are not quality zeros.\n')
        return target
    runner.run=run;runner.evaluate=evaluate
    return runner

if __name__=='__main__':install().main()
