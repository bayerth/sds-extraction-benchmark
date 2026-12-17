"""Request identity and provenance for opt-in OpenAI JSON Schema output."""
import hashlib
import json
import re


def schema_fingerprint(schema):
    return hashlib.sha256(json.dumps(schema, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def response_format(section, schema):
    name = re.sub(r"[^A-Za-z0-9_-]", "_", section)[:64]
    return {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": schema}}


def output_identity(result):
    """Legacy records lack output metadata and retain their original grouping."""
    if not result.get("structured_output", False):
        return "prompt"
    return "json-schema:" + (result.get("schema_sha256") or "unrecorded")


def raw_validation_statistics(rows):
    checked = [row for row in rows if row.get("raw_json_valid") is not None]
    total = len(checked)
    valid_json = sum(bool(row["raw_json_valid"]) for row in checked)
    valid_schema = sum(bool(row.get("raw_schema_valid")) for row in checked)
    return dict(raw_checked_results=total, raw_json_valid_results=valid_json,
                raw_schema_valid_results=valid_schema,
                raw_json_valid_rate=valid_json / total if total else None,
                raw_schema_valid_rate=valid_schema / total if total else None)
