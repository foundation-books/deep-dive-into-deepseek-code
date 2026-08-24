#!/usr/bin/env python3
"""CPU-only reference for stable split-KV attention combination."""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class SplitRecord:
    """One split's normalized output and natural-log normalizer."""

    output: tuple[float, ...]
    logsumexp: float


def _require_vector(name: str, vector: tuple[float, ...]) -> None:
    if not vector:
        raise ValueError(f"{name} must not be empty")
    if any(not math.isfinite(value) for value in vector):
        raise ValueError(f"{name} must contain only finite values")


def _stable_logsumexp(values: tuple[float, ...]) -> float:
    if not values:
        raise ValueError("log-sum-exp needs at least one finite value")
    maximum = max(values)
    return maximum + math.log(math.fsum(math.exp(value - maximum) for value in values))


def attention_record(
    scores: tuple[float, ...],
    values: tuple[tuple[float, ...], ...],
) -> SplitRecord:
    """Compute one normalized attention record using maximum shifting."""
    if not scores:
        raise ValueError("scores must not be empty")
    if len(scores) != len(values):
        raise ValueError("scores and values must have equal length")
    if any(not math.isfinite(score) for score in scores):
        raise ValueError("scores must contain only finite values")

    width = len(values[0])
    for index, vector in enumerate(values):
        _require_vector(f"values[{index}]", vector)
        if len(vector) != width:
            raise ValueError("all value vectors must have equal width")

    logsumexp = _stable_logsumexp(scores)
    weights = tuple(math.exp(score - logsumexp) for score in scores)
    output = tuple(
        math.fsum(
            weight * vector[column]
            for weight, vector in zip(weights, values, strict=True)
        )
        for column in range(width)
    )
    return SplitRecord(output=output, logsumexp=logsumexp)


def combine_split_records(records: tuple[SplitRecord, ...]) -> SplitRecord:
    """Merge normalized split outputs under one global log-sum-exp."""
    if not records:
        raise ValueError("records must not be empty")

    width = len(records[0].output)
    finite_records: list[SplitRecord] = []
    for index, record in enumerate(records):
        _require_vector(f"records[{index}].output", record.output)
        if len(record.output) != width:
            raise ValueError("all split outputs must have equal width")
        if math.isnan(record.logsumexp) or record.logsumexp == math.inf:
            raise ValueError("split logsumexp must be finite or negative infinity")
        if record.logsumexp == -math.inf:
            if any(value != 0.0 for value in record.output):
                raise ValueError("an empty split must publish a zero output")
            continue
        finite_records.append(record)

    if not finite_records:
        raise ValueError("the attention domain must contain a nonempty split")

    global_logsumexp = _stable_logsumexp(
        tuple(record.logsumexp for record in finite_records)
    )
    output = tuple(
        math.fsum(
            math.exp(record.logsumexp - global_logsumexp) * record.output[column]
            for record in finite_records
        )
        for column in range(width)
    )
    return SplitRecord(output=output, logsumexp=global_logsumexp)


def main() -> None:
    first = SplitRecord(output=(1.0, 0.0), logsumexp=1000.0)
    second = SplitRecord(output=(0.0, 1.0), logsumexp=999.0)
    combined = combine_split_records((first, second))
    print(f"logsumexp={combined.logsumexp:.6f}")
    print("output=" + ", ".join(f"{value:.6f}" for value in combined.output))


if __name__ == "__main__":
    main()
