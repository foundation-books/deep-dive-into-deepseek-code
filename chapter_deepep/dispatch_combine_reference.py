#!/usr/bin/env python3
"""CPU-only reference for destination-deduplicated dispatch and combine."""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Route:
    token_id: int
    route_slot: int
    expert_id: int
    destination_rank: int
    weight: float


@dataclass(frozen=True)
class DispatchRecord:
    token_id: int
    destination_rank: int
    payload: tuple[float, ...]
    routes: tuple[Route, ...]


@dataclass(frozen=True)
class RouteOutput:
    token_id: int
    route_slot: int
    value: tuple[float, ...]


def _require_vector(name: str, vector: tuple[float, ...]) -> None:
    if not vector:
        raise ValueError(f"{name} must not be empty")
    if any(not math.isfinite(value) for value in vector):
        raise ValueError(f"{name} must contain only finite values")


def _validate_routes(routes: tuple[Route, ...], num_tokens: int) -> None:
    seen: set[tuple[int, int]] = set()
    for route in routes:
        key = (route.token_id, route.route_slot)
        if key in seen:
            raise ValueError(f"duplicate route identity {key}")
        seen.add(key)
        if route.token_id < 0 or route.token_id >= num_tokens:
            raise ValueError(f"token_id {route.token_id} is outside the payload range")
        if route.route_slot < 0:
            raise ValueError("route_slot must be nonnegative")
        if route.expert_id < 0 or route.destination_rank < 0:
            raise ValueError("expert_id and destination_rank must be nonnegative")
        if not math.isfinite(route.weight) or route.weight < 0:
            raise ValueError("route weight must be finite and nonnegative")


def build_dispatch_records(
    payloads: tuple[tuple[float, ...], ...],
    routes: tuple[Route, ...],
) -> tuple[DispatchRecord, ...]:
    """Emit one payload per token/destination while retaining every route."""
    if not payloads:
        raise ValueError("payloads must not be empty")
    width = len(payloads[0])
    for token_id, payload in enumerate(payloads):
        _require_vector(f"payloads[{token_id}]", payload)
        if len(payload) != width:
            raise ValueError("all payload vectors must have equal width")
    _validate_routes(routes, len(payloads))

    grouped: dict[tuple[int, int], list[Route]] = {}
    for route in routes:
        grouped.setdefault((route.token_id, route.destination_rank), []).append(route)

    return tuple(
        DispatchRecord(
            token_id=token_id,
            destination_rank=destination_rank,
            payload=payloads[token_id],
            routes=tuple(sorted(group, key=lambda route: route.route_slot)),
        )
        for (token_id, destination_rank), group in sorted(grouped.items())
    )


def combine_route_outputs(
    *,
    num_tokens: int,
    routes: tuple[Route, ...],
    contributions: tuple[RouteOutput, ...],
) -> tuple[tuple[float, ...], ...]:
    """Restore token order after checking exact route identity and applying weights."""
    if num_tokens <= 0:
        raise ValueError("num_tokens must be positive")
    _validate_routes(routes, num_tokens)
    expected = {(route.token_id, route.route_slot): route for route in routes}

    received: dict[tuple[int, int], tuple[float, ...]] = {}
    width: int | None = None
    for contribution in contributions:
        key = (contribution.token_id, contribution.route_slot)
        if key not in expected:
            raise ValueError(f"unexpected route contribution {key}")
        if key in received:
            raise ValueError(f"duplicate route contribution {key}")
        _require_vector(f"contribution {key}", contribution.value)
        if width is None:
            width = len(contribution.value)
        elif len(contribution.value) != width:
            raise ValueError("all contribution vectors must have equal width")
        received[key] = contribution.value

    missing = sorted(set(expected) - set(received))
    if missing:
        raise ValueError(f"missing route contributions {missing}")
    if width is None:
        raise ValueError("at least one route contribution is required")

    outputs = [[0.0] * width for _ in range(num_tokens)]
    for key, route in expected.items():
        contribution_value = received[key]
        for column, value in enumerate(contribution_value):
            outputs[route.token_id][column] += route.weight * value
    return tuple(tuple(output) for output in outputs)


def teaching_routes() -> tuple[Route, ...]:
    """Return the chapter's four-token, two-route destination fixture."""
    return (
        Route(0, 0, 1, 0, 0.6),
        Route(0, 1, 6, 3, 0.4),
        Route(1, 0, 2, 1, 0.7),
        Route(1, 1, 7, 3, 0.3),
        Route(2, 0, 4, 2, 0.65),
        Route(2, 1, 5, 2, 0.35),
        Route(3, 0, 0, 0, 0.55),
        Route(3, 1, 3, 1, 0.45),
    )


def main() -> None:
    payloads = ((10.0,), (20.0,), (30.0,), (40.0,))
    records = build_dispatch_records(payloads, teaching_routes())
    print(
        f"payload copies={len(records)}, route slots={sum(len(r.routes) for r in records)}"
    )
    for record in records:
        slots = ",".join(str(route.route_slot) for route in record.routes)
        print(f"token={record.token_id} rank={record.destination_rank} slots={slots}")


if __name__ == "__main__":
    main()
