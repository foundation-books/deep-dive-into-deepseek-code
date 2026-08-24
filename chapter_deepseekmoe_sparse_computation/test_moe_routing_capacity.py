#!/usr/bin/env python3
"""Dependency-light checks for the DeepSeekMoE routing-capacity lab."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import fields
import inspect
import math

import moe_routing_capacity_checkpoint as checkpoint
import moe_routing_capacity_solution as moe
import moe_routing_capacity_starter as starter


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
    for class_name in ("RouteRecord", "CapacityReport"):
        expect_equal(
            field_names(getattr(starter, class_name)),
            field_names(getattr(moe, class_name)),
            f"{class_name} fields",
        )
    for function_name in (
        "top_k_indices",
        "route_weights",
        "route_tokens",
        "expert_loads",
        "capacity_per_expert",
        "apply_capacity",
        "imbalance_ratio",
        "teaching_scores",
    ):
        expect_equal(
            parameter_names(getattr(starter, function_name)),
            parameter_names(getattr(moe, function_name)),
            f"{function_name} parameters",
        )


def check_top_k_and_weights() -> None:
    expect_equal(
        moe.top_k_indices([0.4, 0.4, 0.1], k=2),
        (0, 1),
        "top-k tie break",
    )
    weights = moe.route_weights([0.10, 0.70, 0.15, 0.05], (1, 2))
    expect_equal(
        tuple(round(weight, 6) for weight in weights),
        (0.823529, 0.176471),
        "normalized route weights",
    )
    equal_weights = moe.route_weights([1.0, 1.0, 1.0], (0, 1, 2))
    expect(
        math.isclose(sum(equal_weights), 1.0, rel_tol=0.0, abs_tol=1e-15),
        "normalized route weights must preserve unit mass",
    )
    expect_raises(
        ValueError,
        "k must not exceed",
        lambda: moe.top_k_indices([0.1, 0.2], k=3),
    )
    expect_raises(
        ValueError,
        "positive sum",
        lambda: moe.route_weights([0.0, 0.0], (0, 1)),
    )
    for nonfinite in (math.nan, math.inf, -math.inf):
        expect_raises(
            ValueError,
            "finite",
            lambda nonfinite=nonfinite: moe.route_tokens([[nonfinite, 1.0]], k=1),
        )
        expect_raises(
            ValueError,
            "finite",
            lambda nonfinite=nonfinite: moe.route_weights([1.0, nonfinite], (0,)),
        )


def check_running_example_routes() -> None:
    records = moe.route_tokens(moe.teaching_scores(), k=2)
    expect_equal(len(records), 8, "four tokens with top-2 routing")
    expect_equal(
        records[:4],
        (
            moe.RouteRecord(token_id=0, expert_id=1, rank=0, weight=0.70 / 0.85),
            moe.RouteRecord(token_id=0, expert_id=2, rank=1, weight=0.15 / 0.85),
            moe.RouteRecord(token_id=1, expert_id=0, rank=0, weight=0.50 / 0.70),
            moe.RouteRecord(token_id=1, expert_id=1, rank=1, weight=0.20 / 0.70),
        ),
        "first two token route records",
    )
    expect_equal(
        records[-2:],
        (
            moe.RouteRecord(token_id=3, expert_id=0, rank=0, weight=0.40 / 0.70),
            moe.RouteRecord(token_id=3, expert_id=1, rank=1, weight=0.30 / 0.70),
        ),
        "last token route records",
    )
    expect_raises(
        ValueError,
        "rows must have the same length",
        lambda: moe.route_tokens([[0.1, 0.2], [0.3]], k=1),
    )


def check_capacity_and_imbalance() -> None:
    records = moe.route_tokens(moe.teaching_scores(), k=2)
    loads = moe.expert_loads(records, num_experts=4)
    expect_equal(loads, (2, 3, 2, 1), "expert load histogram")
    expect_equal(moe.imbalance_ratio(loads), 1.5, "max-over-mean imbalance")
    expect_equal(
        moe.capacity_per_expert(
            num_tokens=4,
            k=2,
            num_experts=4,
            capacity_factor=1.0,
        ),
        2,
        "capacity factor 1.0",
    )

    report = moe.apply_capacity(records, num_experts=4, capacity=2)
    expect_equal(report.loads, (2, 2, 2, 1), "accepted loads after capacity")
    expect_equal(report.accepted_routes, 7, "accepted route count")
    expect_equal(report.dropped_routes, 1, "dropped route count")
    expect_equal(report.overload_experts, (1,), "overloaded expert ids")
    expect_equal(
        report.dropped,
        (moe.RouteRecord(token_id=3, expert_id=1, rank=1, weight=0.30 / 0.70),),
        "dropped overflow route",
    )
    expect_equal(report.accepted[3].slot, 1, "expert-local dispatch slot")
    expect_raises(
        ValueError,
        "outside 0..3",
        lambda: moe.expert_loads(
            (moe.RouteRecord(token_id=0, expert_id=4, rank=0, weight=1.0),),
            num_experts=4,
        ),
    )


def check_printed_checkpoint() -> None:
    expect_equal(checkpoint.capacity, 2, "printed checkpoint capacity")
    expect_equal(checkpoint.loads, [2, 2, 2, 1], "printed checkpoint loads")
    expect_equal(
        checkpoint.dropped,
        [(4, 2, 2, 0.428571)],
        "printed checkpoint overflow",
    )


def test_moe_routing_capacity_reference() -> None:
    check_starter_solution_contract()
    check_top_k_and_weights()
    check_running_example_routes()
    check_capacity_and_imbalance()
    check_printed_checkpoint()


def main() -> None:
    test_moe_routing_capacity_reference()
    print("[OK] DeepSeekMoE routing-capacity checks passed")


if __name__ == "__main__":
    main()
