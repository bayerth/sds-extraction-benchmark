"""Frozen four-model seven-theme plans and matched serving adapters."""
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
from unittest.mock import patch

from dotenv import dotenv_values
import httpx

from paper_experiments.thematic_r2_r2_20261211 import runtime as base
from src.connectors import pdf_connector
from src.connectors.openrouter_parameter_client import OpenRouterParameterClient, create_client
from src.connectors.model_runtime import lmstudio_origin

ROOT, OUT = base.ROOT, Path(__file__).resolve().parent
PROVENANCE = json.loads((OUT/'config_provenance.json').read_text())
CONFIGS = {item['arm']:ROOT/item['config'] for item in PROVENANCE}
PLANNED = 280
ORIGINAL_CONNECTION = base.runner.connection_options
ORIGINAL_RUN_CONFIGURATION = base.runner.run_configuration
SOL_ENDPOINT = 'https://api.openai.com/v1'


class DirectSolClient(OpenRouterParameterClient):
    """Preserve the previous Sol temperature/seed omission at the SDK boundary."""
    def _build_chat_request_kwargs(self,*args,**kwargs):
        request=super()._build_chat_request_kwargs(*args,**kwargs)
        if 'seed' in (request.get('extra_body') or {}):
            raise ValueError('Sol seed cannot be supplied through extra_body')
        request.pop('seed',None)
        return request


def sol_connection(provider,base_url,local):
    if (provider,base_url,local)!=('openai',SOL_ENDPOINT,False):
        raise ValueError('Use the approved direct OpenAI endpoint for Sol')
    key=os.getenv('OPENAI_API_KEY_NEW') or dotenv_values(ROOT/'.env',interpolate=False).get('OPENAI_API_KEY_NEW')
    if not key:
        raise ValueError('Set OPENAI_API_KEY_NEW in the environment or project .env')
    return dict(base_url=SOL_ENDPOINT,api_key=key)


def run_configuration(*args,**kwargs):
    settings=ORIGINAL_RUN_CONFIGURATION(*args,**kwargs)
    if settings.get('model')=='gpt-6.2-sol':
        settings.update(request_seed=None,temperature_sent=False,serving_endpoint=SOL_ENDPOINT)
    return settings


def validate_config(arm,cfg):
    if arm not in CONFIGS:
        raise ValueError('Unknown seven-theme model arm')
    if cfg['sections']!=list(base.contract.SEVEN) or set(cfg['sections'])&set(base.contract.FOUR):
        raise ValueError('This plan must contain only the seven new themes')
    assert cfg['reasoning']=='low' and cfg['repetitions']==1
    assert cfg['modes']==['pymupdf','multimodal'] and cfg['strategies']==['zero-shot','zero-shot-cot']
    assert cfg['retry_api_failures_only'] is True and cfg['retry'] is False and cfg['overwrite'] is False
    assert cfg['ascii_normalize'] is False and cfg['null_normalization_policy']=='literal-null-only-v2'
    assert cfg['postprocessing_policy']=='unicode-preserved-null-only-v2'
    assert cfg['evaluation_policy']==base.scorer.EVALUATION_POLICY
    assert cfg['models'][0]['max_output_tokens']==32768 and cfg['timeout']==1800
    assert len(cfg['models'])==1 and len(cfg['documents'])==10
    assert cfg['extra_raw_dirs']==[] and cfg['stop_on_api_failure'] is True
    assert cfg['structured_output'] is False and cfg['versioned_evaluation'] is True
    return cfg


def verify():
    path=OUT/'manifest.json'
    if base.sha(path)!=(OUT/'manifest.sha256').read_text().strip():
        raise ValueError('Seven-theme run protocol manifest changed')
    manifest=json.loads(path.read_text())
    for name,digest in manifest['files'].items():
        if base.sha(ROOT/name)!=digest:
            raise ValueError('Frozen seven-theme run file changed: '+name)
    if base.runner.environment()['packages']!=manifest['packages']:
        raise ValueError('Installed package versions changed; prepare a new revision')
    base.verify()
    return manifest


@contextmanager
def serving(arm):
    base.install()
    with ExitStack() as stack:
        stack.enter_context(patch.object(base.runner,'create_client',create_client))
        stack.enter_context(patch.object(base.runner,'run_configuration',run_configuration))
        if arm=='sol':
            stack.enter_context(patch.object(base.runner,'connection_options',sol_connection))
            stack.enter_context(patch.object(pdf_connector,'OpenAIPDFClient',DirectSolClient))
        yield


def verify_local_selection(cfg):
    """Read the selected catalog only after a manual run command; never reload."""
    model,=cfg['models']
    if model['provider']!='lmstudio':
        return
    selector=model['model']
    options=ORIGINAL_CONNECTION(model['provider'],**cfg['connection'])
    origin=lmstudio_origin(options['base_url'])
    response=httpx.get(origin+'/api/v1/models',timeout=10,headers={'Authorization':'Bearer '+options['api_key']})
    response.raise_for_status()
    matches=[item for item in response.json()['models'] if item.get('key')==selector or selector in (item.get('variants') or []) or any(row.get('id')==selector for row in item.get('loaded_instances',[]))]
    if len(matches)!=1:
        raise ValueError(f'Load exactly one matching Gemma model for {selector}; found {len(matches)}')
    item=matches[0]
    expected='gemma-4-e4b' if selector=='gemma-e4b-4bit' else 'google/gemma-4-31b'
    if item.get('key')!=expected or item.get('format')!='gguf' or (item.get('quantization') or {}).get('name')!='Q4_K_M':
        raise ValueError(f'Expected {expected} GGUF Q4_K_M, got {item.get("key")}/{item.get("format")}/{item.get("quantization")}')
    if selector in (item.get('variants') or []) and item.get('selected_variant')!=selector:
        raise ValueError('Select the configured Q4_K_M variant in LM Studio before starting')
    instances=item.get('loaded_instances',[])
    if len(instances)!=1 or not item.get('capabilities',{}).get('vision'):
        raise ValueError('Load one vision-capable instance; multiple instances are ambiguous')
    instance=instances[0]
    if selector=='gemma-e4b-4bit' and instance.get('id')!=selector:
        raise ValueError('Use the configured gemma-e4b-4bit loaded-instance ID')
    if instance.get('engine') not in [None,'llama.cpp']:
        raise ValueError('Use the GGUF llama.cpp instance')
    context=instance.get('config',{}).get('context_length')
    if not isinstance(context,int) or context<cfg['context_length']:
        raise ValueError(f'Load {selector} manually with context >= {cfg["context_length"]}; actual={context}')
    print(f'Verified {selector}: GGUF Q4_K_M, instance={instance["id"]}, context={context}',flush=True)
