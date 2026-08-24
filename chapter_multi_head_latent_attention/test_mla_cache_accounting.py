#!/usr/bin/env python3
"""Dependency-light checks for the MLA cache-accounting reference formulas."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import fields
import inspect

import mla_v3_cache_checkpoint as checkpoint
import mla_cache_accounting_solution as mla
import mla_cache_accounting_starter as starter
import nope_rope_score_checkpoint as score_checkpoint


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def expect_equal(actual: object, expected: object, label: str) -> None:
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def expect_raises(
    exception_type: type[Exception],
    message_fragment: str,
    callback: Callable[[], object],
) -> None:
    try:
        callback()
    except exception_type as exc:
        if message_fragment not in str(exc):
            raise AssertionError(
                f"expected error to contain {message_fragment!r}, got {exc!r}"
            ) from exc
        return
    raise AssertionError(f"expected {exception_type.__name__}")


def field_names(dataclass_type: type[object]) -> tuple[str, ...]:
    return tuple(field.name for field in fields(dataclass_type))


def parameter_names(callback: Callable[..., object]) -> tuple[str, ...]:
    return tuple(inspect.signature(callback).parameters)


def check_starter_solution_contract() -> None:
    for class_name in ("CacheShape", "CacheComparison"):
        expect_equal(
            field_names(getattr(starter, class_name)),
            field_names(getattr(mla, class_name)),
            f"{class_name} fields",
        )
    for function_name in (
        "standard_kv_token_bytes",
        "mla_token_bytes",
        "token_capacity",
        "compare_cache_shapes",
        "batch_cache_bytes",
        "teaching_shape",
    ):
        expect_equal(
            parameter_names(getattr(starter, function_name)),
            parameter_names(getattr(mla, function_name)),
            f"{function_name} parameters",
        )


def check_token_footprints() -> None:
    shape = mla.teaching_shape()
    standard = mla.standard_kv_token_bytes(
        layers=shape.layers,
        kv_heads=shape.kv_heads,
        key_dim=shape.key_dim,
        value_dim=shape.value_dim,
        bytes_per_element=shape.bytes_per_element,
    )
    latent = mla.mla_token_bytes(
        layers=shape.layers,
        latent_dim=shape.latent_dim,
        rope_dim=shape.rope_dim,
        bytes_per_element=shape.bytes_per_element,
    )
    expect_equal(standard, 393216, "standard KV bytes")
    expect_equal(standard // mla.KIB, 384, "standard KV KiB")
    expect_equal(latent, 55296, "MLA bytes")
    expect_equal(latent // mla.KIB, 54, "MLA KiB")
    expect(latent < standard, "MLA footprint should be smaller than standard KV")


def check_capacity_comparison() -> None:
    comparison = mla.compare_cache_shapes(
        mla.teaching_shape(), memory_bytes=24 * mla.GIB
    )
    expect_equal(
        comparison,
        mla.CacheComparison(
            standard_token_bytes=393216,
            mla_token_bytes=55296,
            bytes_saved_per_token=337920,
            compression_ratio=7.111111,
            standard_capacity_tokens=65536,
            mla_capacity_tokens=466033,
            capacity_gain=7.111099,
        ),
        "24 GiB capacity comparison",
    )
    expect_equal(
        mla.token_capacity(memory_bytes=1, token_bytes=2),
        0,
        "sub-token memory budget",
    )
    boundary = mla.compare_cache_shapes(mla.teaching_shape(), memory_bytes=60_000)
    expect_equal(boundary.standard_capacity_tokens, 0, "boundary standard capacity")
    expect_equal(boundary.mla_capacity_tokens, 1, "boundary MLA capacity")
    expect_equal(
        boundary.capacity_gain,
        None,
        "capacity gain is undefined when the baseline fits no whole token",
    )


def check_batch_accounting_and_validation() -> None:
    expect_equal(
        mla.batch_cache_bytes([1024, 256], 55296),
        70778880,
        "two-request MLA batch bytes",
    )
    expect_equal(mla.batch_cache_bytes([], 55296), 0, "empty batch")
    expect_raises(
        ValueError,
        "kv_heads must be positive",
        lambda: mla.standard_kv_token_bytes(
            layers=48,
            kv_heads=0,
            key_dim=128,
            value_dim=128,
            bytes_per_element=2,
        ),
    )
    expect_raises(
        ValueError,
        "token_counts[1] must be nonnegative",
        lambda: mla.batch_cache_bytes([1, -1], 55296),
    )
    expect_raises(
        ValueError,
        "memory_bytes must be nonnegative",
        lambda: mla.token_capacity(memory_bytes=-1, token_bytes=55296),
    )


def check_printed_checkpoint() -> None:
    expect_equal(
        checkpoint.materialized_values,
        40_960,
        "printed materialized value count",
    )
    expect_equal(checkpoint.mla_values, 576, "printed MLA value count")
    expect_equal(
        (checkpoint.materialized_bytes, checkpoint.mla_bytes),
        (81_920, 1_152),
        "printed BF16 byte counts",
    )
    expect_equal(round(checkpoint.storage_ratio, 2), 71.11, "printed ratio")
    expect_equal(
        tuple(round(value, 12) for value in score_checkpoint.one_behind),
        (5.0, 0.0, 5.0),
        "one-position NoPE/RoPE score split",
    )
    expect_equal(
        tuple(round(value, 12) for value in score_checkpoint.two_behind),
        (5.0, -1.0, 4.0),
        "two-position NoPE/RoPE score split",
    )


def test_mla_cache_accounting_reference() -> None:
    check_starter_solution_contract()
    check_token_footprints()
    check_capacity_comparison()
    check_batch_accounting_and_validation()
    check_printed_checkpoint()


def main() -> None:
    test_mla_cache_accounting_reference()
    print("[OK] MLA cache accounting checks passed")


if __name__ == "__main__":
    main()
