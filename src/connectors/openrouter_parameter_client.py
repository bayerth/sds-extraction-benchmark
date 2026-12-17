"""Opt-in hosted parameter omission; frozen connector behavior is preserved."""
from src.connectors import pdf_connector as base
from src.connectors.model_runtime import resolve_protocol


class OpenRouterParameterClient(base.OpenAIPDFClient):
    """Omit unsupported temperature without relaxing required parameter routing."""

    def _build_chat_request_kwargs(self, *args, **kwargs):
        request = super()._build_chat_request_kwargs(*args, **kwargs)
        if "temperature" in (request.get("extra_body") or {}):
            raise ValueError("Temperature cannot be supplied through extra_body in this condition")
        request.pop("temperature", None)
        return request


def create_client(provider, model, logger=None, protocol=None, context_length=None,
                  manage_context=True, omit_temperature=False, **kwargs):
    """Use the special client only when explicitly selected for OpenRouter."""
    if not omit_temperature:
        return base.create_client(provider, model, logger=logger, protocol=protocol,
                                  context_length=context_length, manage_context=manage_context, **kwargs)
    if provider != "openrouter":
        raise ValueError("omit_temperature is supported only for OpenRouter")
    protocol = resolve_protocol(provider, protocol)
    logger = logger if logger is not None else base.DEFAULT_CONSOLE_LOGGER
    sdk_kwargs = {key: kwargs.pop(key) for key in ("base_url", "api_key") if key in kwargs}
    sdk = base.OpenAI(**sdk_kwargs, timeout=base.request_timeout(kwargs.pop("timeout", None)),
                      max_retries=0)
    client = OpenRouterParameterClient(sdk, model, logger=logger, **kwargs)
    client.protocol = protocol
    client.runtime_info = dict(context_length_requested=context_length, context_length_loaded=None,
                               context_verified=False, context_action="not_applicable", instance_id=None,
                               temperature_sent=False, temperature_effective="provider default; not verified")
    logger.info("OpenRouter request settings: temperature=omitted (unsupported by selected model)")
    return client
