"""Verify the manually loaded E4B instance before starting the paper run."""
import httpx

from src.connectors.model_runtime import lmstudio_origin
from src.run_extract_batch import connection_options


def verify_selection(cfg):
    model, = cfg["models"]
    alias = model["model"]
    options = connection_options(model["provider"], **cfg["connection"])
    origin = lmstudio_origin(options["base_url"])
    response = httpx.get(origin + "/api/v1/models", timeout=10,
                         headers={"Authorization": "Bearer " + options["api_key"]})
    response.raise_for_status()
    matches = [(item, instance) for item in response.json()["models"]
               for instance in item.get("loaded_instances", []) if instance.get("id") == alias]
    if len(matches) != 1:
        raise ValueError(f"Expected one loaded instance named {alias} at {origin}, found {len(matches)}.")
    item, instance = matches[0]
    quantization = (item.get("quantization") or {}).get("name")
    if item.get("key") != "gemma-4-e4b" or item.get("format") != "gguf" or quantization != "Q4_K_M":
        raise ValueError(f"Expected Gemma E4B GGUF Q4_K_M for {alias}, got "
                         f"{item.get('key')}, {item.get('format')}, {quantization}.")
    if instance.get("engine") != "llama.cpp" or not item.get("capabilities", {}).get("vision"):
        raise ValueError(f"Expected a vision-capable llama.cpp instance for {alias}.")
    if len(item["loaded_instances"]) != 1:
        raise ValueError(f"Multiple instances share the catalog quantization metadata for {alias}.")
    context = instance.get("config", {}).get("context_length")
    if not isinstance(context, int) or context < cfg["context_length"]:
        raise ValueError(f"Instance {alias} has context {context}, required {cfg['context_length']}.")
    print(f"Verified {alias}: model={item['key']}, format={item.get('format')}, "
          f"quantization={quantization}, context={context}", flush=True)
