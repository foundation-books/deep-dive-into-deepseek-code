#!/usr/bin/env python3
"""Dependency-light checks for the DeepEP dispatch/combine semantic reference."""

from __future__ import annotations

from collections.abc import Callable

from dispatch_combine_reference import (
    Route,
    RouteOutput,
    build_dispatch_records,
    combine_route_outputs,
    teaching_routes,
)
import dispatch_combine_checkpoint as checkpoint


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


def check_destination_deduplication() -> None:
    payloads = ((10.0,), (20.0,), (30.0,), (40.0,))
    records = build_dispatch_records(payloads, teaching_routes())
    if len(records) != 7:
        raise AssertionError(f"expected 7 payload copies, got {len(records)}")
    if sum(len(record.routes) for record in records) != 8:
        raise AssertionError("destination deduplication must retain all 8 routes")

    shared_rank = [
        record
        for record in records
        if (record.token_id, record.destination_rank) == (2, 2)
    ]
    if len(shared_rank) != 1:
        raise AssertionError("token 2 should emit one payload copy to rank 2")
    if tuple(route.expert_id for route in shared_rank[0].routes) != (4, 5):
        raise AssertionError("the rank-2 payload must retain both expert routes")
    assert checkpoint.token_2_rank_2 == (2, 2, "x2", ((0, 4), (1, 5)))


def check_weighted_combine_and_order() -> None:
    routes = teaching_routes()
    contributions = tuple(
        RouteOutput(
            token_id=route.token_id,
            route_slot=route.route_slot,
            value=(float(route.expert_id), float(route.expert_id + 10)),
        )
        for route in reversed(routes)
    )
    outputs = combine_route_outputs(
        num_tokens=4,
        routes=routes,
        contributions=contributions,
    )
    expected_first_coordinates = (3.0, 3.5, 4.35, 1.35)
    for token_id, expected in enumerate(expected_first_coordinates):
        actual = outputs[token_id][0]
        if abs(actual - expected) > 1e-12:
            raise AssertionError(
                f"token {token_id} combine: expected {expected}, got {actual}"
            )
        if abs(outputs[token_id][1] - (expected + 10.0)) > 1e-12:
            raise AssertionError(f"token {token_id} second coordinate is incorrect")


def check_identity_rejections() -> None:
    routes = (Route(0, 0, 4, 2, 1.0),)
    contribution = RouteOutput(0, 0, (4.0,))
    expect_raises(
        "missing route contributions",
        lambda: combine_route_outputs(
            num_tokens=1,
            routes=routes,
            contributions=(),
        ),
    )
    expect_raises(
        "duplicate route contribution",
        lambda: combine_route_outputs(
            num_tokens=1,
            routes=routes,
            contributions=(contribution, contribution),
        ),
    )
    expect_raises(
        "unexpected route contribution",
        lambda: combine_route_outputs(
            num_tokens=1,
            routes=routes,
            contributions=(RouteOutput(0, 1, (4.0,)),),
        ),
    )
    expect_raises(
        "duplicate route identity",
        lambda: build_dispatch_records(
            ((1.0,),),
            (routes[0], Route(0, 0, 5, 2, 0.5)),
        ),
    )
    expect_raises(
        "nonnegative",
        lambda: build_dispatch_records(
            ((1.0,),),
            (Route(0, 0, 4, -1, 1.0),),
        ),
    )
    expect_raises(
        "finite and nonnegative",
        lambda: build_dispatch_records(
            ((1.0,),),
            (Route(0, 0, 4, 2, -0.5),),
        ),
    )


def test_dispatch_combine_reference() -> None:
    check_destination_deduplication()
    check_weighted_combine_and_order()
    check_identity_rejections()


def main() -> None:
    test_dispatch_combine_reference()
    print("[OK] DeepEP dispatch/combine reference checks passed")


if __name__ == "__main__":
    main()
