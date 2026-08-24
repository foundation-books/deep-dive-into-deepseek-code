#!/usr/bin/env python3
"""Dependency-free V4 accounting and speculative-state reference."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence


CACHE_FIELDS = (
    "csa_compressed_blocks",
    "hca_compressed_blocks",
    "csa_indexer_entries",
    "sliding_window_tokens",
    "uncompressed_tail_tokens",
)


def _nonnegative_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def validate_context_budget(record: Mapping[str, object]) -> dict[str, int]:
    """Validate input, completion, and slack against one context limit."""

    limit = _nonnegative_int(record.get("limit"), "limit")
    input_tokens = _nonnegative_int(record.get("input"), "input")
    completion = _nonnegative_int(record.get("completion"), "completion")
    slack = _nonnegative_int(record.get("slack"), "slack")
    if limit <= 0 or input_tokens + completion > limit:
        raise ValueError("request budgets exceed the context limit")
    if input_tokens + completion + slack != limit:
        raise ValueError("declared slack does not close the context ledger")
    return {
        "limit": limit,
        "input": input_tokens,
        "completion": completion,
        "slack": slack,
    }


def validate_visible_usage(record: Mapping[str, object]) -> dict[str, int]:
    """Validate visible prompt hit/miss accounting."""

    usage = {
        name: _nonnegative_int(record.get(name), name)
        for name in ("prompt", "cache_hit", "cache_miss", "completion")
    }
    if usage["prompt"] != usage["cache_hit"] + usage["cache_miss"]:
        raise ValueError("prompt tokens must equal cache-hit plus cache-miss tokens")
    return usage


def resource_estimate(usage: Mapping[str, int], weights: Mapping[str, object]) -> float:
    """Apply declared weights to token counts measured in millions."""

    result = 0.0
    for name in ("cache_hit", "cache_miss", "completion"):
        weight = weights.get(name)
        if (
            not isinstance(weight, (int, float))
            or isinstance(weight, bool)
            or weight < 0
        ):
            raise ValueError(f"resource weight {name} must be non-negative")
        result += usage[name] / 1_000_000 * float(weight)
    return result


def validate_heterogeneous_cache(record: Mapping[str, object]) -> dict[str, int]:
    """Keep the five serving-side V4 state classes distinct."""

    inventory = {
        name: _nonnegative_int(record.get(name), name) for name in CACHE_FIELDS
    }
    block = _nonnegative_int(record.get("compression_block_tokens"), "block size")
    if block <= 0:
        raise ValueError("compression block size must be positive")
    if inventory["uncompressed_tail_tokens"] >= block:
        raise ValueError("uncompressed tail must be shorter than one complete block")
    inventory["compression_block_tokens"] = block
    return inventory


def greedy_speculative_commit(
    prefix: Sequence[str], draft: Sequence[str], target: Sequence[str]
) -> dict[str, object]:
    """Apply greedy prefix acceptance without committing a rejected suffix."""

    if not prefix or not draft or len(draft) != len(target):
        raise ValueError("prefix must be nonempty and draft/target widths must match")
    if any(
        not isinstance(token, str) or not token for token in (*prefix, *draft, *target)
    ):
        raise ValueError("tokens must be nonempty strings")
    accepted: list[str] = []
    rejected: list[str] = []
    mismatch: int | None = None
    for index, (proposal, choice) in enumerate(zip(draft, target, strict=True)):
        if proposal == choice:
            accepted.append(proposal)
            continue
        mismatch = index
        accepted.append(choice)
        rejected = list(draft[index:])
        break
    if mismatch is None:
        accepted = list(draft)
    committed = [*prefix, *accepted]
    return {
        "accepted_extension": accepted,
        "rejected_draft_suffix": rejected,
        "first_mismatch": mismatch,
        "committed_prefix": committed,
        "persistent_state_length": len(committed),
    }


def build_report(case: Mapping[str, object]) -> dict[str, object]:
    """Build the fixed external/internal cache and commit matrix."""

    context = case.get("context")
    usage_record = case.get("usage")
    weights = case.get("resource_weights")
    cache = case.get("heterogeneous_cache")
    speculative = case.get("speculative")
    if (
        not isinstance(context, dict)
        or not isinstance(usage_record, dict)
        or not isinstance(weights, dict)
        or not isinstance(cache, dict)
        or not isinstance(speculative, dict)
    ):
        raise ValueError("case requires five record objects")
    prefix = speculative.get("committed_prefix")
    draft = speculative.get("draft")
    target = speculative.get("target")
    if (
        not isinstance(prefix, list)
        or not isinstance(draft, list)
        or not isinstance(target, list)
    ):
        raise ValueError("speculative token records must be lists")
    usage = validate_visible_usage(usage_record)
    return {
        "context": validate_context_budget(context),
        "usage": usage,
        "resource_units": resource_estimate(usage, weights),
        "heterogeneous_cache": validate_heterogeneous_cache(cache),
        "speculative": greedy_speculative_commit(prefix, draft, target),
        "interpretation_limit": "record validation, not a V4 runtime or speedup result",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value
