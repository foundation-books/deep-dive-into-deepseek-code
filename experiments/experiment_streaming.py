# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_streaming.py
"""Typed validation for streaming experiment traces."""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping, Sequence
from typing import TypeGuard, TypedDict

from experiments.experiment_types import JsonObject, require_json_object


class StreamingAssertion(TypedDict):
    ok: bool
    chunk_count: int
    terminal_finish_type: object
    problems: list[str]


def _normalized_chunks(
    trace: Mapping[str, object], problems: list[str]
) -> list[JsonObject]:
    chunks = trace.get("chunks", [])
    if not isinstance(chunks, list) or not chunks:
        problems.append("missing chunks")
        return []
    normalized: list[JsonObject] = []
    for index, chunk in enumerate(chunks):
        if not isinstance(chunk, dict):
            problems.append(f"chunk {index} is not an object")
            normalized.append({})
            continue
        normalized_chunk = require_json_object(chunk, f"chunk {index}")
        normalized.append(normalized_chunk)
        _validate_chunk(index, normalized_chunk, problems)
    return normalized


def _validate_chunk(
    index: int, chunk: Mapping[str, object], problems: list[str]
) -> None:
    for field in ("elapsed_seconds", "text_chars", "completion_tokens"):
        if field not in chunk:
            problems.append(f"chunk {index} missing {field}")
    if not _is_nonnegative_finite_number(chunk.get("elapsed_seconds")):
        problems.append(f"chunk {index} has invalid elapsed_seconds")
    for field in ("text_chars", "completion_tokens"):
        value = chunk.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            problems.append(f"chunk {index} has invalid {field}")


def _is_nonnegative_finite_number(value: object) -> TypeGuard[int | float]:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and value >= 0
    )


def _finish_type(chunk: Mapping[str, object]) -> object:
    finish = chunk.get("finish_reason")
    return finish.get("type") if isinstance(finish, dict) else finish


def _moved_backward(values: Sequence[object], *, finite_numbers: bool = False) -> bool:
    for earlier, later in itertools.pairwise(values):
        if finite_numbers:
            if (
                _is_nonnegative_finite_number(earlier)
                and _is_nonnegative_finite_number(later)
                and float(later) < float(earlier)
            ):
                return True
        elif (
            isinstance(earlier, int)
            and not isinstance(earlier, bool)
            and isinstance(later, int)
            and not isinstance(later, bool)
            and later < earlier
        ):
            return True
    return False


def streaming_consistency_assertion(
    trace: Mapping[str, object], *, expected_finish_types: set[str]
) -> StreamingAssertion:
    problems: list[str] = []
    chunks = _normalized_chunks(trace, problems)
    elapsed = [chunk.get("elapsed_seconds") for chunk in chunks]
    text_chars = [chunk.get("text_chars") for chunk in chunks]
    completion_tokens = [chunk.get("completion_tokens") for chunk in chunks]
    finish_types = [_finish_type(chunk) for chunk in chunks]
    if _moved_backward(elapsed, finite_numbers=True):
        problems.append("elapsed time moved backward")
    if _moved_backward(text_chars):
        problems.append("visible text length moved backward")
    if _moved_backward(completion_tokens):
        problems.append("completion token count moved backward")
    if any(finish_type is not None for finish_type in finish_types[:-1]):
        problems.append("nonterminal chunk carried a finish reason")
    terminal_finish_type = finish_types[-1] if finish_types else None
    if terminal_finish_type is not None and not isinstance(terminal_finish_type, str):
        problems.append(
            f"terminal finish type is not a string: {terminal_finish_type!r}"
        )
    elif terminal_finish_type not in expected_finish_types:
        problems.append(f"unexpected terminal finish type {terminal_finish_type!r}")
    return {
        "ok": not problems,
        "chunk_count": len(chunks),
        "terminal_finish_type": (
            terminal_finish_type if isinstance(terminal_finish_type, str) else ""
        ),
        "problems": problems,
    }


def assert_streaming_consistency(
    trace: Mapping[str, object], *, expected_finish_types: set[str]
) -> StreamingAssertion:
    assertion = streaming_consistency_assertion(
        trace, expected_finish_types=expected_finish_types
    )
    if not assertion["ok"]:
        raise AssertionError("; ".join(assertion["problems"]))
    return assertion
