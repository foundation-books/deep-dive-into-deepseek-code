#!/usr/bin/env python3
"""Dependency-free V3 pretraining state and checkpoint accounting reference."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence, cast


REQUIRED_CHECKPOINT_FIELDS = (
    "parameters",
    "optimizer",
    "scheduler",
    "rng",
    "data",
    "metadata",
)


def _positive_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def stored_parameter_count(
    dense: int, shared: int, router: int, routed_experts: Sequence[int]
) -> int:
    """Count the complete stored trainable state."""

    values = [dense, shared, router, *routed_experts]
    if len(routed_experts) == 0 or any(value <= 0 for value in values):
        raise ValueError("parameter counts must be positive and include experts")
    return sum(values)


def validate_routing(tokens: int, top_k: int, expert_loads: Sequence[int]) -> int:
    """Check the pre-capacity route-count conservation law."""

    if tokens <= 0 or top_k <= 0 or not expert_loads:
        raise ValueError("routing dimensions must be positive")
    if any(load < 0 for load in expert_loads):
        raise ValueError("expert loads must be non-negative")
    expected = tokens * top_k
    if sum(expert_loads) != expected:
        raise ValueError("expert loads must sum to tokens * top_k")
    return expected


def missing_checkpoint_fields(fields: Sequence[str]) -> tuple[str, ...]:
    """Return resume-state fields absent from a checkpoint record."""

    present = set(fields)
    return tuple(field for field in REQUIRED_CHECKPOINT_FIELDS if field not in present)


def _memory_rows(
    stored: int,
    tokens: int,
    assignments: int,
    storage: Mapping[str, object],
) -> tuple[dict[str, int], int]:
    """Build logical memory rows and return the optimizer shard count."""

    parameter_bytes = _positive_int(storage.get("parameter_bytes"), "parameter_bytes")
    gradient_bytes = _positive_int(storage.get("gradient_bytes"), "gradient_bytes")
    moment_bytes = _positive_int(
        storage.get("optimizer_moment_bytes"), "optimizer_moment_bytes"
    )
    moments = _positive_int(storage.get("optimizer_moments"), "optimizer_moments")
    activation_bytes = _positive_int(
        storage.get("activation_bytes"), "activation_bytes"
    )
    activation_width = _positive_int(
        storage.get("activation_width"), "activation_width"
    )
    origin_bytes = _positive_int(
        storage.get("origin_record_bytes"), "origin_record_bytes"
    )
    rows = {
        "parameters": stored * parameter_bytes,
        "gradients": stored * gradient_bytes,
        "optimizer": stored * moment_bytes * moments,
        "activations": tokens * activation_width * activation_bytes,
        "dispatch": assignments * (activation_width * activation_bytes + origin_bytes),
        "combine": assignments * activation_width * activation_bytes,
        "temporary": _positive_int(storage.get("temporary_bytes"), "temporary_bytes"),
    }
    return rows, _positive_int(storage.get("optimizer_shards"), "optimizer_shards")


def build_report(case: Mapping[str, object]) -> dict[str, object]:
    """Build the chapter's fixed logical memory and recovery ledger."""

    parameters = case.get("parameters")
    routing = case.get("routing")
    storage = case.get("storage")
    fields = case.get("checkpoint_fields")
    if (
        not isinstance(parameters, dict)
        or not isinstance(routing, dict)
        or not isinstance(storage, dict)
    ):
        raise ValueError("case requires parameters, routing, and storage objects")
    if not isinstance(fields, list) or not all(
        isinstance(field, str) for field in fields
    ):
        raise ValueError("checkpoint_fields must be a string list")

    routed = parameters.get("routed_experts")
    loads = routing.get("expert_loads")
    if not isinstance(routed, list) or not isinstance(loads, list):
        raise ValueError("routed_experts and expert_loads must be lists")
    routed_values = [_positive_int(value, "routed expert size") for value in routed]
    if not all(
        isinstance(value, int) and not isinstance(value, bool) for value in loads
    ):
        raise ValueError("expert_loads must contain integers")
    load_values = cast(list[int], loads)
    if len(routed_values) != len(load_values):
        raise ValueError("expert sizes and load vector must have equal width")

    stored = stored_parameter_count(
        _positive_int(parameters.get("dense"), "dense"),
        _positive_int(parameters.get("shared"), "shared"),
        _positive_int(parameters.get("router"), "router"),
        routed_values,
    )
    tokens = _positive_int(routing.get("tokens"), "tokens")
    top_k = _positive_int(routing.get("top_k"), "top_k")
    assignments = validate_routing(tokens, top_k, load_values)

    rows, shards = _memory_rows(stored, tokens, assignments, storage)
    communication = max(rows["dispatch"], rows["combine"])
    peak = (
        sum(
            rows[name]
            for name in (
                "parameters",
                "gradients",
                "optimizer",
                "activations",
                "temporary",
            )
        )
        + communication
    )
    missing = missing_checkpoint_fields(fields)
    if missing:
        raise ValueError(f"checkpoint is not recoverable; missing {', '.join(missing)}")

    return {
        "stored_parameters": stored,
        "route_assignments": assignments,
        "expert_loads": load_values,
        "rows_bytes": rows,
        "communication_peak_bytes": communication,
        "logical_peak_bytes": peak,
        "optimizer_bytes_per_shard": rows["optimizer"] / shards,
        "checkpoint": {"recoverable": True, "fields": list(fields)},
        "interpretation_limit": "toy logical state, not V3 production training",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "training_state_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))
