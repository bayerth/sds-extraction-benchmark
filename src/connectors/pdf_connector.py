"""PDF-capable subclasses of the rwu_llmconnector clients.

The rwu_llmconnector package (v0.2.0) only sends text.  The classes below add
``send_pdf_request(prompt, pdf_path, ...)`` which submits a PDF document together
with the prompt, without modifying the package itself.

Input variants (cf. paper, Sec. "Data Processing Pipeline"):
  * ``file``   - native PDF upload (OpenAI ``file`` content part, Gemini inline bytes
                 or Files-API URI, Anthropic ``document`` block)
  * ``images`` - every page rendered with PyMuPDF to JPEG/PNG and sent as base64
                 images (paper: GPT-4o; also used for local vision models in
                 Ollama / LM Studio)

All methods return the package's usual 5-tuple
``(text, prompt_tokens, completion_tokens, reasoning_tokens, runtime)`` and update
the cumulative counters of :class:`rwu_llmconnector.LLMClient`.
Pass extraction instructions via ``system_message`` and document content via
``user_message`` / ``pdf_path``. Each provider maps these to its native API.
"""

from __future__ import annotations

import base64
from copy import deepcopy
import logging
import math
import json
import jsonschema
import time
from pathlib import Path

import pymupdf as fitz
import httpx
from google import genai
from google.genai import types
from openai import OpenAI
from rwu_llmconnector import GeminiClient, LLMClient, OllamaClient, OpenAIClient
from rwu_llmconnector import get_print_logger as get_console_logger
from src.connectors.model_runtime import resolve_protocol, ensure_lmstudio_context, lmstudio_origin

# Anthropic is optional; other providers remain usable without its SDK.
try:
    import anthropic
except ImportError:
    anthropic = None

PDF_MODES = ("file", "images")
DEFAULT_CONSOLE_LOGGER = get_console_logger(__name__, level=logging.INFO)
OPENAI_TIMEOUT_SECONDS = 1200


def request_timeout(value=None):
    """Resolve positive finite SDK read/write/pool timeout in seconds."""
    if value is None:
        value = OPENAI_TIMEOUT_SECONDS
    if isinstance(value, bool):
        raise ValueError("timeout must be a positive finite number of seconds")
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("timeout must be a positive finite number of seconds")
    return httpx.Timeout(seconds, connect=5.0)


def api_error_details(error):
    """Keep the final SDK exception and raw HTTP body, without request headers."""
    response = getattr(error, "response", None)
    body = getattr(response, "text", None) if response is not None else None
    if body is None:
        body = getattr(error, "body", None)
    if isinstance(body, bytes):
        body = body.decode("utf-8", errors="replace")
    status = getattr(error, "status_code", None)
    if status is None and response is not None:
        status = getattr(response, "status_code", None)
    return dict(exception_type=type(error).__name__, message=str(error),
                http_status=status, response_body=body)


# --------------------------------------------------------------------------- helpers
def render_pdf_pages(pdf_path, dpi=150, fmt="jpeg", max_pages=None, jpg_quality=85):
    """Render PDF pages with PyMuPDF; returns list of raw image bytes."""
    images = []
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc):
            if max_pages is not None and i >= max_pages:
                break
            # Higher resolution preserves small print but increases the request size.
            pix = page.get_pixmap(dpi=dpi)
            if fmt == "jpeg":
                images.append(pix.tobytes("jpeg", jpg_quality=jpg_quality))
            else:
                images.append(pix.tobytes("png"))
    return images


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def make_scanned_pdf(pdf_path, out_path, dpi=100, grayscale=True):
    """Create an image-only ("scanned") copy of a PDF (no text layer).

    Supports the reviewer request to test degraded / scanned SDS: the text
    pipeline then has no native text, the multimodal pipeline must do OCR.
    """
    src = fitz.open(pdf_path)
    dst = fitz.open()
    cs = fitz.csGRAY if grayscale else fitz.csRGB
    for page in src:
        pix = page.get_pixmap(dpi=dpi, colorspace=cs)
        new = dst.new_page(width=page.rect.width, height=page.rect.height)
        # Embed only pixels so the copy has no searchable text layer.
        new.insert_image(new.rect, stream=pix.tobytes("jpeg", jpg_quality=60))
    dst.save(out_path)
    return out_path


class PDFRequestMixin:
    """Shared bookkeeping for PDF requests (mirrors LLMClient.send_request)."""

    pdf_mode = "file"
    image_dpi = 150

    def send_pdf_request(
            self,
            user_message,
            pdf_path,
            system_message=None,
            temperature=None,
            model=None,
            pdf_mode=None,
            max_output_tokens=None,
            logger=None,
            trailing_text=None,
            response_format=None,
            **kwargs,
            ):
        """Send the document with an optional final task after its PDF/image content."""
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            raise FileNotFoundError(pdf_path)
        model = model if model is not None else self.model
        temperature = temperature if temperature is not None else self.temperature
        mode = pdf_mode or self.pdf_mode
        if mode not in PDF_MODES:
            raise ValueError(f"pdf_mode must be one of {PDF_MODES}")
        log = self._resolve_logger(logger)
        self.last_api_error = None
        log.info(f"-- PDF request ({mode}) model={model} file={pdf_path.name} --")
        max_output_tokens = self._resolve_max_output_tokens(max_output_tokens, **kwargs)
        if response_format is not None and not isinstance(self, OpenAIPDFClient):
            raise ValueError("Structured output requires an OpenAI-compatible client")
        if response_format is not None:
            self.last_structured_response = {}
        start = time.time()
        try:
            extra = dict(trailing_text=trailing_text) if trailing_text is not None else {}
            if response_format is not None:
                extra["response_format"] = response_format
            text, p_tok, c_tok, r_tok = self._call_with_pdf(
                    user_message, pdf_path, system_message, temperature, model, mode,
                    max_output_tokens, log, **extra,
                    )
        except Exception as e:  # keep experiments running, but record the error
            self.last_api_error = api_error_details(e)
            log.exception("PDF request failed")
            text, p_tok, c_tok, r_tok = f"Error: {e}", 0, 0, 0
        runtime = time.time() - start
        # Some providers omit usage counts; normalize them before accumulating totals.
        p_tok, c_tok, r_tok = p_tok or 0, c_tok or 0, r_tok or 0
        self.total_runtime += runtime
        self.total_prompt_tokens += p_tok
        self.total_completion_tokens += c_tok
        self.total_reasoning_tokens += r_tok
        log.info(f"runtime {runtime:,.2f}s, prompt {p_tok:,}, completion {c_tok:,}")
        return text, p_tok, c_tok, r_tok, runtime

    def _call_with_pdf(self, user_message, pdf_path, system_message, temperature,
                       model, mode, max_output_tokens, log, trailing_text=None
                       ):  # pragma: no cover
        raise NotImplementedError


# --------------------------------------------------------------------------- OpenAI
class OpenAIPDFClient(PDFRequestMixin, OpenAIClient):
    """OpenAI (or any OpenAI-compatible endpoint, e.g. LM Studio ``/v1``).

    ``pdf_mode="images"`` reproduces the paper's GPT-4o setup (base64 JPEG pages);
    ``pdf_mode="file"`` uses the native PDF file input of the Chat Completions API.
    """

    def __init__(self, client, model, pdf_mode="images", image_dpi=150, reasoning=None, service_tier=None, extra_body=None,
                 logger=DEFAULT_CONSOLE_LOGGER, **kwargs
                 ):
        if service_tier is not None and (not isinstance(service_tier, str) or not service_tier.strip()):
            raise ValueError("service_tier must be a non-empty string")
        if extra_body is not None and not isinstance(extra_body, dict):
            raise ValueError("extra_body must be a mapping")
        if extra_body and "service_tier" in extra_body:
            raise ValueError("Set service_tier directly, not inside extra_body")
        self.service_tier = service_tier
        self.extra_body = deepcopy(extra_body)
        super().__init__(client, model, logger=logger, **kwargs)
        self.pdf_mode = pdf_mode
        self.image_dpi = image_dpi
        # YAML may parse unquoted on/off as booleans.
        self.reasoning = ("on" if reasoning else "off") if isinstance(reasoning, bool) else reasoning
        self.last_api_error = None
        self.logger.info(f"OpenAI connection settings: timeout={client.timeout}, "
                         f"max_retries={client.max_retries}")
        self.logger.info("OpenAI request settings: reasoning_effort=%s",
                         self.reasoning if self.reasoning is not None else "omitted")
        self.logger.debug(f"OpenAIPDFClient initialized with pdf_mode={self.pdf_mode}, image_dpi={self.image_dpi:,}")

    def _build_chat_request_kwargs(self, *args, **kwargs):
        request = super()._build_chat_request_kwargs(*args, **kwargs)
        request["model"] = getattr(self, "request_model", self.model)
        if self.service_tier is not None:
            request["service_tier"] = self.service_tier
        if self.extra_body is not None:
            request["extra_body"] = deepcopy(self.extra_body)
        if self.reasoning is not None:
            request["reasoning_effort"] = self.reasoning
        return request

    def _call_client(self, request_kwargs, logger=None):
        """Capture exceptions before the connector replaces them with an error marker.

        Keep the parent request handling, SDK retries and response accounting intact.
        Like the connector's history, this scoped hook assumes sequential client use.
        """
        self.last_api_error = None
        completions = self.client.chat.completions
        original_create = completions.create

        def capture_create(*args, **kwargs):
            try:
                return original_create(*args, **kwargs)
            except Exception as error:
                self.last_api_error = api_error_details(error)
                raise

        completions.create = capture_create
        try:
            return super()._call_client(request_kwargs, logger=logger)
        finally:
            completions.create = original_create

    def _call_with_pdf(self, user_message, pdf_path, system_message, temperature,
                       model, mode, max_output_tokens, log, trailing_text=None, response_format=None
                       ):
        content = [{"type": "text", "text": user_message}]
        if mode == "file":
            content.append(
                    {
                            "type": "file",
                            "file": {
                                    "filename": pdf_path.name,
                                    "file_data": "data:application/pdf;base64," + b64(pdf_path.read_bytes()),
                                    },
                            }
                    )
        else:
            for img in render_pdf_pages(pdf_path, dpi=self.image_dpi, fmt="jpeg"):
                content.append(
                        {
                                "type": "image_url",
                                "image_url": {"url": "data:image/jpeg;base64," + b64(img), "detail": "high"},
                                }
                        )
        if trailing_text is not None:
            content.append({"type": "text", "text": trailing_text})
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": content})
        req = self._build_chat_request_kwargs(
                messages,
                model,
                temperature,
                max_output_tokens=max_output_tokens
                )
        if response_format is not None:
            req["response_format"] = response_format
            return self._structured_completion(req)
        choice, p, c, r, *_ = self._call_client(req, logger=log)
        if choice is None:
            return "Error: No valid response from API.", p, c, r
        return choice.message.content or "", p, c, r


    def _structured_completion(self, request):
        """Keep the complete non-streaming response and validate reasoning-only JSON."""
        request["stream"] = False
        response = self.client.chat.completions.create(**request)
        payload = response.model_dump(mode="json")
        self.last_structured_response = dict(raw_api_response=payload, response_source="content")
        choices = payload.get("choices") or []
        if not choices:
            return "Error: No valid response from API.", 0, 0, 0
        choice = choices[0]
        message = choice.get("message") or {}
        self.last_structured_response.update(finish_reason=choice.get("finish_reason"),
                                             refusal=message.get("refusal"))
        text = message.get("content") or ""
        if message.get("refusal"):
            text = ""
            self.last_structured_response["response_source"] = "refusal"
        elif not text.strip():
            reasoning = message.get("reasoning_content")
            if isinstance(reasoning, str):
                try:
                    obj = json.loads(reasoning)
                    jsonschema.validate(obj, request["response_format"]["json_schema"]["schema"])
                except (ValueError, jsonschema.ValidationError):
                    pass
                else:
                    text = reasoning
                    self.last_structured_response["response_source"] = "reasoning_content"
        usage = payload.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}
        return (text, usage.get("prompt_tokens") or 0, usage.get("completion_tokens") or 0,
                details.get("reasoning_tokens") or 0)

    def send_structured_request(self, user_message, system_message=None, temperature=None,
                                max_output_tokens=None, logger=None, response_format=None, **kwargs):
        """Text equivalent of the structured PDF request, with identical provenance."""
        log = self._resolve_logger(logger)
        messages = ([{"role": "system", "content": system_message}] if system_message else [])
        messages.append({"role": "user", "content": user_message})
        request = self._build_chat_request_kwargs(messages, self.model,
            self.temperature if temperature is None else temperature,
            max_output_tokens=self._resolve_max_output_tokens(max_output_tokens, **kwargs),
            response_format=response_format)
        self.last_structured_response = {}
        self.last_api_error = None
        started = time.monotonic()
        try:
            text, p, c, r = self._structured_completion(request)
        except Exception as error:
            self.last_api_error = api_error_details(error)
            log.exception("Structured text request failed")
            text, p, c, r = f"Error: {error}", 0, 0, 0
        elapsed = time.monotonic() - started
        self.total_runtime += elapsed
        self.total_prompt_tokens += p
        self.total_completion_tokens += c
        self.total_reasoning_tokens += r
        return text, p, c, r, elapsed


def LMStudioPDFClient(model, base_url="http://localhost:1234/v1", api_key="lm-studio",
                      logger=DEFAULT_CONSOLE_LOGGER, timeout=None, **kwargs
                      ):
    """LM Studio via its OpenAI-compatible endpoint (vision models, page images)."""
    return OpenAIPDFClient(
            OpenAI(base_url=base_url, api_key=api_key,
                   timeout=request_timeout(timeout), max_retries=0), model,
            pdf_mode=kwargs.pop("pdf_mode", "images"), logger=logger, **kwargs
            )


# --------------------------------------------------------------------------- Gemini
class GeminiPDFClient(PDFRequestMixin, GeminiClient):
    """Gemini with native PDF input.

    ``use_files_api=True`` uploads the PDF and references it by URI (paper setup,
    "cloud URIs"); otherwise the bytes are sent inline.  Unlike the base
    GeminiClient (which hard-codes the model id) the configured model is used,
    and plain prompts are sent without the base class's XML ontology template.
    """

    def __init__(self, client, model, use_files_api=False, pdf_mode="file",
                 logger=DEFAULT_CONSOLE_LOGGER, **kwargs
                 ):
        super().__init__(client, model, logger=logger, **kwargs)
        # The current Gemini base constructor does not forward logger by keyword.
        self.logger = logger if logger is not None else DEFAULT_CONSOLE_LOGGER
        self.use_files_api = use_files_api
        self.pdf_mode = pdf_mode

    def _gen(self, parts, system_message, temperature, model, max_output_tokens):
        cfg = types.GenerateContentConfig(
                temperature=temperature,
                max_output_tokens=max_output_tokens,
                system_instruction=system_message or None,
                )
        resp = self.client.models.generate_content(
                model=model, contents=[types.Content(role="user", parts=parts)], config=cfg
                )
        u = resp.usage_metadata
        p = getattr(u, "prompt_token_count", 0) if u else 0
        c = getattr(u, "candidates_token_count", 0) if u else 0
        r = (getattr(u, "thoughts_token_count", 0) or 0) if u else 0
        return resp.text or "", p, c, r

    def _call_with_pdf(self, user_message, pdf_path, system_message, temperature,
                       model, mode, max_output_tokens, log, trailing_text=None
                       ):
        parts = [types.Part.from_text(text=user_message)]
        if mode == "images":
            for img in render_pdf_pages(pdf_path, dpi=self.image_dpi, fmt="jpeg"):
                parts.append(types.Part.from_bytes(data=img, mime_type="image/jpeg"))
        elif self.use_files_api:
            # Reference an uploaded PDF instead of embedding its bytes in the request.
            f = self.client.files.upload(file=str(pdf_path))
            parts.append(types.Part.from_uri(file_uri=f.uri, mime_type="application/pdf"))
        else:
            parts.append(
                    types.Part.from_bytes(
                            data=pdf_path.read_bytes(),
                            mime_type="application/pdf"
                            )
                    )
        if trailing_text is not None:
            parts.append(types.Part.from_text(text=trailing_text))
        return self._gen(parts, system_message, temperature, model, max_output_tokens)

    def send_text_request(self, user_message, system_message=None, temperature=None,
                          model=None, max_output_tokens=None, **kwargs
                          ):
        """Plain text request with the configured model (for the PyMuPDF pipeline)."""
        model = model or self.model
        temperature = self.temperature if temperature is None else temperature
        start = time.time()
        text, p, c, r = self._gen(
                [types.Part.from_text(text=user_message)], system_message,
                temperature, model,
                self._resolve_max_output_tokens(max_output_tokens, **kwargs)
                )
        runtime = time.time() - start
        self.total_runtime += runtime
        self.total_prompt_tokens += p or 0
        self.total_completion_tokens += c or 0
        self.total_reasoning_tokens += r or 0
        return text, p or 0, c or 0, r or 0, runtime


# --------------------------------------------------------------------------- Ollama
class OllamaPDFClient(PDFRequestMixin, OllamaClient):
    """Ollama vision models (e.g. qwen2.5vl, llama3.2-vision, gemma3): page images."""

    def __init__(self, model, image_dpi=150, max_pages=None,
                 logger=DEFAULT_CONSOLE_LOGGER, **kwargs
                 ):
        super().__init__(model, logger=logger, **kwargs)
        # The current Ollama base constructor does not forward logger by keyword.
        self.logger = logger if logger is not None else DEFAULT_CONSOLE_LOGGER
        self.pdf_mode = "images"
        self.image_dpi = image_dpi
        self.max_pages = max_pages

    def _call_with_pdf(self, user_message, pdf_path, system_message, temperature,
                       model, mode, max_output_tokens, log, trailing_text=None
                       ):
        if mode != "images":
            raise ValueError("Ollama supports only pdf_mode='images'")
        imgs = render_pdf_pages(pdf_path, dpi=self.image_dpi, fmt="png", max_pages=self.max_pages)
        if trailing_text is not None:
            user_message += f"\n\n{trailing_text}"
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": user_message, "images": [b64(i) for i in imgs]})
        req = {"model": model, "messages": messages,
               "options": self._build_ollama_options(temperature, max_output_tokens)}
        resp, p, c, r, _ = self._call_client(req, logger=log)
        if resp is None:
            return "Error: No valid response from Ollama API.", p, c, r
        return resp["message"]["content"] or "", p, c, r


# --------------------------------------------------------------------------- Anthropic
class AnthropicPDFClient(PDFRequestMixin, LLMClient):
    """Claude via the Anthropic SDK (paper: Claude 3.7 Sonnet received native PDFs).

    rwu_llmconnector has no Anthropic client, so this subclasses LLMClient
    directly and implements both text and PDF requests.  Requires ``anthropic``.
    """

    def __init__(self, client, model, pdf_mode="file", max_output_tokens=16000, image_dpi=150,
                 logger=DEFAULT_CONSOLE_LOGGER, **kwargs
                 ):
        super().__init__(
                client, model, max_output_tokens=max_output_tokens,
                logger=logger, **kwargs
                )
        self.pdf_mode = pdf_mode
        self.image_dpi = image_dpi
        self.last_api_error = None

    def list_models(self):
        return [m.id for m in self.client.models.list().data]

    def _messages(self, content, system_message, temperature, model, max_output_tokens):
        kw = dict(
                model=getattr(self, "request_model", model), max_tokens=max_output_tokens or 16000, temperature=temperature,
                messages=[{"role": "user", "content": content}]
                )
        if system_message:
            kw["system"] = system_message
        self.last_api_error = None
        try:
            resp = self.client.messages.create(**kw)
        except Exception as error:
            self.last_api_error = api_error_details(error)
            raise
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        return text, resp.usage.input_tokens, resp.usage.output_tokens, 0

    def call_client(self, user_message, system_message=None, ignore_history=False,
                    temperature=0, model=None, write_to_file=False, integrations=None,
                    max_output_tokens=None, logger=None, **kwargs
                    ):
        start = time.time()
        try:
            text, p, c, r = self._messages(
                    [{"type": "text", "text": user_message}],
                    system_message, temperature, model or self.model,
                                                 max_output_tokens or self.max_output_tokens
                    )
        except Exception as e:
            self._resolve_logger(logger).exception("Anthropic call failed")
            return None, None, None, None, None
        self.history.append({"role": "assistant", "content": text})
        return text, p, c, r, time.time() - start

    def call_client_with_tools(self, *a, **k):
        raise NotImplementedError("tool calling not needed here")

    def _call_with_pdf(self, user_message, pdf_path, system_message, temperature,
                       model, mode, max_output_tokens, log, trailing_text=None
                       ):
        if mode == "file":
            doc = [{"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                                   "data": b64(pdf_path.read_bytes())}}]
        else:
            doc = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                "data": b64(i)}}
                   for i in render_pdf_pages(pdf_path, dpi=self.image_dpi)]
        content = doc + [{"type": "text", "text": user_message}]
        if trailing_text is not None:
            content.append({"type": "text", "text": trailing_text})
        return self._messages(content, system_message, temperature, model, max_output_tokens)


# --------------------------------------------------------------------------- factory
def create_client(provider, model, logger=None, protocol=None, context_length=None, manage_context=True, **kwargs):
    """Create a PDF-capable client. provider: openai | gemini | anthropic | ollama | lmstudio.

    Extra kwargs: ``base_url``/``api_key`` (openai, lmstudio), ``host`` (ollama),
    ``pdf_mode``, ``image_dpi``, ``use_files_api`` (gemini).
    """
    provider = provider.lower()
    protocol = resolve_protocol(provider, protocol)
    logger = logger if logger is not None else DEFAULT_CONSOLE_LOGGER
    runtime = dict(context_length_requested=context_length, context_length_loaded=None,
                   context_verified=False, context_action="not_applicable", instance_id=None)
    if provider == "lmstudio":
        origin = lmstudio_origin(kwargs.get("base_url") or "http://localhost:1234/v1")
        kwargs["base_url"] = origin + "/v1" if protocol == "openai" else origin
        if protocol == "anthropic" and kwargs.get("reasoning") is not None:
            raise ValueError("reasoning mapping is not implemented for protocol=anthropic; omit it or use openai")
        if protocol == "anthropic" and anthropic is None:
            raise ImportError("Anthropic protocol requires: uv sync --extra anthropic")
        if manage_context:
            runtime = ensure_lmstudio_context(model, context_length, origin, kwargs.get("api_key"),
                timeout=request_timeout(kwargs.get("timeout")).read, logger=logger)
        else:
            runtime["context_action"] = "dry_run"
        if protocol == "anthropic":
            kwargs.pop("reasoning", None)
            sdk_kwargs = {key: kwargs.pop(key) for key in ("api_key", "base_url") if key in kwargs}
            client = AnthropicPDFClient(anthropic.Anthropic(**sdk_kwargs,
                timeout=request_timeout(kwargs.pop("timeout", None)), max_retries=0),
                model, logger=logger, **kwargs)
        else:
            client = LMStudioPDFClient(model, logger=logger, **kwargs)
        client.protocol = protocol
        client.runtime_info = runtime
        client.request_model = runtime.get("instance_id") or model
        return client
    logger.info(f"Creating PDF client for provider={provider}, model={model}")
    if provider in ("openai", "openrouter"):
        # Pass SDK connection settings separately from extraction settings.
        oa_kw = {k: kwargs.pop(k) for k in ("base_url", "api_key") if k in kwargs}
        openai_client = OpenAI(**oa_kw, timeout=request_timeout(kwargs.pop("timeout", None)),
                               max_retries=0)
        client = OpenAIPDFClient(openai_client, model, logger=logger, **kwargs)
        client.protocol = protocol
        client.runtime_info = runtime
        return client
    if provider == "gemini":
        api_key = kwargs.pop("api_key", None)
        base_url = kwargs.pop("base_url", None)
        sdk_kwargs = {"api_key": api_key} if api_key else {}
        if base_url:
            sdk_kwargs["http_options"] = types.HttpOptions(base_url=base_url)
        return GeminiPDFClient(
                genai.Client(**sdk_kwargs),
                model, logger=logger, **kwargs
                )
    if provider == "anthropic":
        if anthropic is None:
            raise ImportError("Anthropic requires the optional dependency: uv sync --extra anthropic")
        sdk_kwargs = {k: kwargs.pop(k) for k in ("api_key", "base_url") if k in kwargs}
        return AnthropicPDFClient(anthropic.Anthropic(**sdk_kwargs), model, logger=logger, **kwargs)
    if provider == "ollama":
        return OllamaPDFClient(model, logger=logger, **kwargs)
    raise ValueError(f"unknown provider {provider}")


def send_text(client, prompt, system_message=None, **kwargs):
    """Text request that works uniformly for all clients above."""
    if kwargs.get("response_format") is not None:
        if not isinstance(client, OpenAIPDFClient):
            raise ValueError("Structured output requires an OpenAI-compatible client")
        return client.send_structured_request(prompt, system_message=system_message, **kwargs)
    if isinstance(client, GeminiPDFClient):
        return client.send_text_request(prompt, system_message=system_message, **kwargs)
    # Keep each section independent of previous prompts and responses.
    client.clear_history()
    result = client.send_request(prompt, system_message=system_message, ignore_history=True, **kwargs)
    # New connector versions return LLMCallResult; older versions return a tuple.
    return result.as_tuple() if callable(getattr(result, "as_tuple", None)) else result
