# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_types.py
"""Shared structural types for experiment configuration and evidence JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypeAlias, TypedDict, cast


JsonScalar: TypeAlias = str | int | float | bool | None
JsonValue: TypeAlias = JsonScalar | list["JsonValue"] | dict[str, "JsonValue"]
JsonObject: TypeAlias = dict[str, JsonValue]


class EvidenceRecordIdentity(TypedDict):
    schema_version: int
    record_id: str
    status: str


class EvidenceRecord(EvidenceRecordIdentity, total=False):
    """Required identity plus common optional objects for versioned evidence."""

    model: JsonObject
    metrics: JsonObject
    sample_source: JsonObject


def require_json_object(value: object, context: str) -> JsonObject:
    """Narrow a decoded JSON value to an object with string keys."""

    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ValueError(f"{context} did not contain a JSON object")
    return cast(JsonObject, value)


def load_json_object(path: Path) -> JsonObject:
    """Decode one UTF-8 JSON object through the shared structural boundary."""

    with path.open(encoding="utf-8") as handle:
        payload: object = json.load(handle)
    return require_json_object(payload, str(path))


def load_evidence_record(path: Path) -> EvidenceRecord:
    """Decode a versioned evidence record and validate its required fields."""

    payload = load_json_object(path)
    required_types: tuple[tuple[str, type[object]], ...] = (
        ("schema_version", int),
        ("record_id", str),
        ("status", str),
    )
    for field, expected_type in required_types:
        value = payload.get(field)
        if not isinstance(value, expected_type) or isinstance(value, bool):
            raise ValueError(
                f"{path}: evidence field {field} must be {expected_type.__name__}"
            )
    for field in ("model", "metrics", "sample_source"):
        value = payload.get(field)
        if value is not None and not isinstance(value, dict):
            raise ValueError(f"{path}: evidence field {field} must be an object")
    return cast(EvidenceRecord, payload)
