"""Provider/protocol selection and LM Studio load-time context management."""
from urllib.parse import urlsplit, urlunsplit

import httpx


DEFAULT_PROTOCOLS = {'lmstudio': 'openai', 'openrouter': 'openai', 'openai': 'openai',
                     'anthropic': 'anthropic', 'gemini': 'gemini', 'ollama': 'ollama'}
EXAMPLE_STRATEGIES = {'few-shot', 'fewshot', 'chain-of-thought', 'few-shot-cot', 'fewshot-cot', 'mscot', 'few-fix-shot', 'single-shot-en', 'single-shot-de'}


def resolve_protocol(provider, protocol=None):
    provider = provider.lower()
    selected = protocol or DEFAULT_PROTOCOLS.get(provider)
    allowed = {'openai', 'anthropic'} if provider == 'lmstudio' else {DEFAULT_PROTOCOLS.get(provider)}
    if selected is None or selected not in allowed:
        raise ValueError(f'Unsupported provider/protocol combination: {provider}/{selected}')
    return selected


def select_context_length(strategy, context_length=None, context_length_few_shot=None):
    for name, value in (('context_length', context_length), ('context_length_few_shot', context_length_few_shot)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value <= 0):
            raise ValueError(f'{name} must be a positive integer')
    return (context_length_few_shot if strategy in EXAMPLE_STRATEGIES and context_length_few_shot is not None
            else context_length)


def lmstudio_origin(base_url):
    parts = urlsplit(str(base_url))
    if parts.scheme not in ('http', 'https') or not parts.netloc or parts.username or parts.password:
        raise ValueError('LM Studio base_url must be an HTTP(S) endpoint without userinfo')
    # Compatibility endpoints use /v1; native management endpoints use /api/v1.
    path = parts.path.rstrip('/')
    if path.endswith('/v1'):
        path = path[:-3]
    return urlunsplit((parts.scheme, parts.netloc, path, '', '')).rstrip('/')


def ensure_lmstudio_context(model, requested, base_url, api_key=None, timeout=1200, logger=None):
    """Reuse a sufficient instance; otherwise reload only the selected model.

    Fail closed if the native API cannot verify the actual context. Never unload
    other models or silently fall back to a smaller context.
    """
    select_context_length('zero-shot', requested)
    info = dict(context_length_requested=requested, context_length_loaded=None,
                context_verified=False, context_action='not_requested', instance_id=None)
    if requested is None:
        return info
    origin = lmstudio_origin(base_url)
    headers = {'Authorization': f'Bearer {api_key}'} if api_key else {}
    with httpx.Client(headers=headers, timeout=httpx.Timeout(timeout, connect=5), follow_redirects=False) as client:
        def request(method, endpoint, body=None):
            response = client.request(method, origin + '/api/v1/' + endpoint, json=body)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as error:
                # A 404 can refer to a model identifier, not only an absent route.
                detail = f'LM Studio {method} /api/v1/{endpoint}: HTTP {response.status_code}'
                if body and 'model' in body:
                    detail += f"; model={body['model']}"
                detail += f'; response body: {response.text}'
                if response.status_code == 404 and endpoint == 'models/load':
                    detail += ('; native loading failed. Load the same model manually in LM Studio '
                               f'with context >= {requested}, then rerun; a sufficient loaded instance '
                               'will be reused without calling the load endpoint.')
                raise httpx.HTTPStatusError(detail, request=response.request, response=response) from error
            return response.json()

        def find_model(models):
            matches = [item for item in models if item.get('key') == model or
                       model in (item.get('variants') or []) or
                       any(instance.get('id') == model for instance in item.get('loaded_instances', []))]
            if len(matches) != 1:
                raise ValueError(f'Expected one LM Studio model for {model}; found {len(matches)}')
            return matches[0]

        item = find_model(request('GET', 'models')['models'])
        maximum = item.get('max_context_length')
        if isinstance(maximum, int) and requested > maximum:
            raise ValueError(f'Requested context {requested} exceeds {model} maximum {maximum}')
        expected_variant = model if model in (item.get('variants') or []) else item.get('selected_variant')
        if expected_variant and expected_variant != item.get('selected_variant'):
            raise ValueError(f'Choose {expected_variant} in LM Studio before loading; '
                             'the native load endpoint takes the catalog model key, not a variant selector')
        instances = item.get('loaded_instances', [])
        sufficient = [instance for instance in instances
                      if isinstance(instance.get('config', {}).get('context_length'), int)
                      and instance['config']['context_length'] >= requested]
        if sufficient:
            instance = max(sufficient, key=lambda value: value['config']['context_length'])
            action = 'reused'
        else:
            # If multiple undersized instances exist, don't choose one to unload arbitrarily.
            selected = [instance for instance in instances if instance.get('id') == model]
            if not selected and len(instances) == 1:
                selected = instances
            if instances and len(selected) != 1:
                raise ValueError(f'Ambiguous undersized LM Studio instances for {model}')
            if selected:
                request('POST', 'models/unload', {'instance_id': selected[0]['id']})
            load_key = item['key']
            preserved = {key: value for key, value in (selected[0].get('config', {}) if selected else {}).items()
                         if key in ('eval_batch_size', 'flash_attention', 'num_experts', 'offload_kv_cache_to_gpu')}
            loaded = request('POST', 'models/load', dict(preserved, model=load_key, context_length=requested,
                                                       echo_load_config=True))
            instance_id = loaded.get('instance_id')
            if not instance_id:
                raise ValueError('LM Studio load response omitted instance_id')
            # Independently verify server state rather than treating requested settings as applied.
            verified_models = [value for value in request('GET', 'models')['models'] if value.get('key') == item['key']]
            if len(verified_models) != 1:
                raise ValueError('Loaded LM Studio model could not be verified')
            verified = verified_models[0]
            if expected_variant and verified.get('selected_variant') != expected_variant:
                raise ValueError(f'LM Studio variant verification failed: requested={expected_variant}, '
                                 f"actual={verified.get('selected_variant')}")
            matching = [value for value in verified.get('loaded_instances', []) if value.get('id') == instance_id]
            if len(matching) != 1:
                raise ValueError(f'Loaded LM Studio instance {instance_id} could not be verified')
            instance = matching[0]
            action = 'reloaded' if selected else 'loaded'
        actual = instance.get('config', {}).get('context_length')
        if not isinstance(actual, int) or actual < requested:
            raise ValueError(f'LM Studio context verification failed: requested={requested}, actual={actual}')
        info.update(context_length_loaded=actual, context_verified=True, context_action=action,
                    instance_id=instance['id'], model_key=item['key'],
                    model_format=item.get('format'), selected_variant=item.get('selected_variant'),
                    load_config=instance.get('config', {}))
        if logger:
            logger.info('LM Studio context: requested=%s loaded=%s action=%s instance=%s',
                        requested, actual, action, instance['id'])
    return info
