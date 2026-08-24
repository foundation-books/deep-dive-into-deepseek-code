#!/usr/bin/env python3
"""Dependency-light checks for the split-KV log-sum-exp reference."""

from __future__ import annotations

from collections.abc import Callable
import math

from split_kv_lse_reference import (
    SplitRecord,
    attention_record,
    combine_split_records,
)


def expect_close(actual: float, expected: float, label: str) -> None:
    if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def expect_raises(message_fragment: str, callback: Callable[[], object]) -> None:
    try:
        callback()
    except ValueError as exc:
        if message_fragment not in str(exc):
            raise AssertionError(
                f"expected error to contain {message_fragment!r}, got {exc!r}"
            ) from exc
        return
    raise AssertionError("expected ValueError")


def check_large_logits() -> None:
    combined = combine_split_records(
        (
            SplitRecord(output=(1.0, 0.0), logsumexp=1000.0),
            SplitRecord(output=(0.0, 1.0), logsumexp=999.0),
        )
    )
    expect_close(combined.logsumexp, 1000.3132616875182, "large-logit LSE")
    expect_close(combined.output[0], 0.7310585786300168, "first split weight")
    expect_close(combined.output[1], 0.2689414213699995, "second split weight")


def check_partition_invariance() -> None:
    scores = (5.0, 1.0, 4.0, -2.0)
    values = ((1.0, 2.0), (3.0, 1.0), (-1.0, 4.0), (2.0, -3.0))
    direct = attention_record(scores, values)
    combined = combine_split_records(
        (
            attention_record(scores[:2], values[:2]),
            attention_record(scores[2:], values[2:]),
        )
    )
    expect_close(combined.logsumexp, direct.logsumexp, "partition-invariant LSE")
    for column, (actual, expected) in enumerate(
        zip(combined.output, direct.output, strict=True)
    ):
        expect_close(actual, expected, f"partition-invariant output[{column}]")


def check_empty_splits_and_validation() -> None:
    nonempty = SplitRecord(output=(2.0, -1.0), logsumexp=3.0)
    empty = SplitRecord(output=(0.0, 0.0), logsumexp=-math.inf)
    if combine_split_records((empty, nonempty)) != nonempty:
        raise AssertionError("an empty split should not change the combined record")

    expect_raises(
        "nonempty split",
        lambda: combine_split_records((empty, empty)),
    )
    expect_raises(
        "zero output",
        lambda: combine_split_records(
            (SplitRecord(output=(1.0, 0.0), logsumexp=-math.inf),)
        ),
    )
    expect_raises(
        "equal width",
        lambda: combine_split_records(
            (
                SplitRecord(output=(1.0,), logsumexp=0.0),
                SplitRecord(output=(1.0, 2.0), logsumexp=0.0),
            )
        ),
    )
    expect_raises(
        "finite values",
        lambda: combine_split_records(
            (SplitRecord(output=(math.inf,), logsumexp=0.0),)
        ),
    )
    expect_raises(
        "finite or negative infinity",
        lambda: combine_split_records(
            (SplitRecord(output=(1.0,), logsumexp=math.inf),)
        ),
    )


def test_split_kv_lse_reference() -> None:
    check_large_logits()
    check_partition_invariance()
    check_empty_splits_and_validation()


def main() -> None:
    test_split_kv_lse_reference()
    print("[OK] FlashMLA split-KV reference checks passed")


if __name__ == "__main__":
    main()
