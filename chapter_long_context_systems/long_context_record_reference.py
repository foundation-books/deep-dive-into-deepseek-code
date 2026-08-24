#!/usr/bin/env python3
"""Dependency-free long-context workload, grading, and accounting reference."""

from __future__ import annotations

from collections import defaultdict
import json
import math
from pathlib import Path
from typing import Mapping, Sequence, cast


def _positive_integer(record: Mapping[str, object], name: str) -> int:
    """Read one positive integer field."""

    value = record.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _number(record: Mapping[str, object], name: str) -> float:
    """Read one non-boolean numeric field for downstream validation."""

    value = record.get(name)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")
    return float(value)


def _required_list(record: Mapping[str, object], name: str) -> list[object]:
    value = record.get(name)
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    return value


def _document_length(record: Mapping[str, object]) -> int:
    value = record.get("document_tokens")
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError("document_tokens must be a positive integer")
    return value


def _validated_positions(
    length: int, evidence: list[object], distractors: list[object]
) -> tuple[list[int], list[int]]:
    positions = [*evidence, *distractors]
    if not all(
        isinstance(position, int) and not isinstance(position, bool)
        for position in positions
    ):
        raise ValueError("positions must be integers")
    typed_positions = cast(list[int], positions)
    if len(set(typed_positions)) != len(typed_positions):
        raise ValueError("evidence and distractor positions must be unique")
    if any(not 0 <= position < length for position in typed_positions):
        raise ValueError("evidence and distractor positions must be in range")
    split = len(evidence)
    return typed_positions[:split], typed_positions[split:]


def _validated_identifiers(
    evidence: list[object],
    distractors: list[object],
    required_records: list[object],
    distractor_records: list[object],
) -> tuple[list[str], list[str]]:
    identifiers = [*required_records, *distractor_records]
    if not identifiers:
        raise ValueError("record identifiers must not be empty")
    if not all(
        isinstance(identifier, str) and identifier for identifier in identifiers
    ):
        raise ValueError("record identifiers must be nonempty strings")
    if len(evidence) != len(required_records):
        raise ValueError("each required record needs one declared position")
    if len(distractors) != len(distractor_records):
        raise ValueError("each distractor record needs one declared position")
    split = len(required_records)
    typed_identifiers = cast(list[str], identifiers)
    return typed_identifiers[:split], typed_identifiers[split:]


def validate_instance(record: Mapping[str, object]) -> dict[str, object]:
    """Validate evidence and distractor ownership inside one document length."""

    length = _document_length(record)
    evidence = _required_list(record, "evidence_positions")
    distractors = _required_list(record, "distractor_positions")
    required_records = _required_list(record, "required_records")
    distractor_records = _required_list(record, "distractor_records")
    answer = record.get("required_answer")
    if not isinstance(answer, str) or not answer:
        raise ValueError("required_answer must be a nonempty string")
    evidence_positions, distractor_positions = _validated_positions(
        length, evidence, distractors
    )
    required_ids, distractor_ids = _validated_identifiers(
        evidence, distractors, required_records, distractor_records
    )
    return {
        "document_tokens": length,
        "evidence_positions": evidence_positions,
        "distractor_positions": distractor_positions,
        "required_records": required_ids,
        "distractor_records": distractor_ids,
        "required_answer": answer,
    }


def grade_atlas_output(
    output: str,
    required_records: Sequence[str],
    distractor_records: Sequence[str],
    required_answer: str,
) -> dict[str, bool]:
    """Score target-record retrieval and answer synthesis separately."""

    if not isinstance(output, str):
        raise ValueError("output must be text")
    retrieval = all(
        identifier in output for identifier in required_records
    ) and not any(identifier in output for identifier in distractor_records)
    synthesis = required_answer.casefold() in output.casefold()
    return {
        "retrieval": retrieval,
        "synthesis": synthesis,
        "joint": retrieval and synthesis,
    }


def aggregate_position_rows(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Aggregate matched records without pooling placement denominators."""

    buckets: dict[str, list[Mapping[str, object]]] = defaultdict(list)
    for row in rows:
        placement = row.get("placement")
        if not isinstance(placement, str) or placement not in {
            "front",
            "middle",
            "end",
        }:
            raise ValueError("placement must be front, middle, or end")
        buckets[placement].append(row)
    result: dict[str, object] = {}
    for placement in ("front", "middle", "end"):
        bucket = buckets.get(placement, [])
        if not bucket:
            raise ValueError("every position bucket requires at least one row")
        result[placement] = {
            "count": len(bucket),
            "retrieval_rate": sum(bool(row.get("retrieval")) for row in bucket)
            / len(bucket),
            "synthesis_rate": sum(bool(row.get("synthesis")) for row in bucket)
            / len(bucket),
            "joint_rate": sum(bool(row.get("joint")) for row in bucket) / len(bucket),
        }
    return result


def prefix_reuse_totals(
    prefix_tokens: int, suffix_tokens: int, requests: int
) -> dict[str, int]:
    """Partition idealized logical prompt positions across a request sequence."""

    if min(prefix_tokens, suffix_tokens, requests) <= 0:
        raise ValueError("prefix, suffix, and request counts must be positive")
    total = requests * (prefix_tokens + suffix_tokens)
    reused = (requests - 1) * prefix_tokens
    prefilled = prefix_tokens + requests * suffix_tokens
    if total != reused + prefilled:
        raise AssertionError("reuse accounting failed to conserve prompt positions")
    return {"prompt": total, "reused": reused, "prefilled": prefilled}


def admission_record(
    capacity: float, active: float, projected: float
) -> dict[str, object]:
    """Evaluate one projected cache/workspace admission record."""

    if any(
        not math.isfinite(value) or value < 0 for value in (capacity, active, projected)
    ):
        raise ValueError("admission memory values must be finite and non-negative")
    if capacity <= 0:
        raise ValueError("capacity must be positive")
    total = active + projected
    return {
        "admitted": total <= capacity,
        "capacity_gib": capacity,
        "projected_total_gib": total,
        "overflow_gib": max(0.0, total - capacity),
    }


def fairness_record(record: Mapping[str, object]) -> dict[str, object]:
    """Check short-request tail bounds and long-request progress separately."""

    numeric_names = (
        "short_baseline_p95_ttft",
        "short_mixed_p95_ttft",
        "maximum_ratio",
        "maximum_absolute_ttft",
        "long_request_starvation_seconds",
        "maximum_starvation_seconds",
    )
    values: dict[str, float] = {}
    for name in numeric_names:
        value = record.get(name)
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(f"{name} must be a finite non-negative number")
        values[name] = float(value)
    if values["short_baseline_p95_ttft"] <= 0 or values["maximum_ratio"] <= 0:
        raise ValueError("baseline TTFT and maximum ratio must be positive")
    progressed = record.get("long_request_progressed")
    if not isinstance(progressed, bool):
        raise ValueError("long_request_progressed must be a boolean")
    ratio = values["short_mixed_p95_ttft"] / values["short_baseline_p95_ttft"]
    short_pass = (
        ratio <= values["maximum_ratio"]
        and values["short_mixed_p95_ttft"] <= values["maximum_absolute_ttft"]
    )
    long_pass = (
        progressed
        and values["long_request_starvation_seconds"]
        <= values["maximum_starvation_seconds"]
    )
    return {
        "short_tail_pass": short_pass,
        "long_progress_pass": long_pass,
        "overall_fairness_pass": short_pass and long_pass,
        "short_tail_ratio": ratio,
    }


def build_report(case: Mapping[str, object]) -> dict[str, object]:
    """Build the fixed AtlasLedger workload and systems record."""

    instance_record = case.get("instance")
    position_rows = case.get("position_rows")
    reuse = case.get("prefix_reuse")
    admission = case.get("admission")
    fairness = case.get("fairness")
    if not isinstance(instance_record, dict) or not isinstance(position_rows, list):
        raise ValueError("case requires instance and position_rows")
    if (
        not isinstance(reuse, dict)
        or not isinstance(admission, dict)
        or not isinstance(fairness, dict)
    ):
        raise ValueError("case requires reuse, admission, and fairness objects")
    instance = validate_instance(instance_record)
    required_records = cast(list[str], instance["required_records"])
    distractor_records = cast(list[str], instance["distractor_records"])
    required_answer = cast(str, instance["required_answer"])
    graded_rows: list[dict[str, object]] = []
    for row in position_rows:
        if not isinstance(row, dict) or not isinstance(row.get("output"), str):
            raise ValueError("each position row requires output text")
        scores = grade_atlas_output(
            row["output"],
            required_records,
            distractor_records,
            required_answer,
        )
        graded_rows.append({"placement": row.get("placement"), **scores})
    return {
        "instance": instance,
        "position_rows": graded_rows,
        "position_summary": aggregate_position_rows(graded_rows),
        "prefix_reuse": prefix_reuse_totals(
            _positive_integer(reuse, "prefix_tokens"),
            _positive_integer(reuse, "suffix_tokens"),
            _positive_integer(reuse, "requests"),
        ),
        "admission": admission_record(
            _number(admission, "capacity_gib"),
            _number(admission, "active_gib"),
            _number(admission, "projected_request_gib"),
        ),
        "fairness": fairness_record(fairness),
        "interpretation_limit": "deterministic workload records, not model or runtime measurements",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value
