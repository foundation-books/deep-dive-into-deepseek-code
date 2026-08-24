#!/usr/bin/env python3
"""Starter formulas for the DeepSeekMoE routing-capacity lab."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RouteRecord:
    token_id: int
    expert_id: int
    rank: int
    weight: float
    slot: int | None = None


@dataclass(frozen=True)
class CapacityReport:
    accepted: tuple[RouteRecord, ...]
    dropped: tuple[RouteRecord, ...]
    loads: tuple[int, ...]
    accepted_routes: int
    dropped_routes: int
    overload_experts: tuple[int, ...]


def todo(name: str) -> None:
    raise NotImplementedError(f"Fill the TODO implementation for {name}.")


def require_positive_int(name: str, value: int) -> None:
    if value <= 0:
        raise ValueError(f"{name} must be positive")


def require_nonnegative_int(name: str, value: int) -> None:
    if value < 0:
        raise ValueError(f"{name} must be nonnegative")


def top_k_indices(scores: list[float], k: int) -> tuple[int, ...]:
    """Return top-k expert ids, breaking score ties by smaller expert id."""
    todo("top_k_indices")


def route_weights(
    scores: list[float], selected_experts: tuple[int, ...]
) -> tuple[float, ...]:
    """Return normalized route weights for selected experts."""
    todo("route_weights")


def route_tokens(score_matrix: list[list[float]], k: int) -> tuple[RouteRecord, ...]:
    """Convert a token-by-expert score matrix into route records."""
    todo("route_tokens")


def expert_loads(records: tuple[RouteRecord, ...], num_experts: int) -> tuple[int, ...]:
    """Count route records per expert."""
    todo("expert_loads")


def capacity_per_expert(
    *,
    num_tokens: int,
    k: int,
    num_experts: int,
    capacity_factor: float,
) -> int:
    """Return the ceil-average route capacity per expert."""
    todo("capacity_per_expert")


def apply_capacity(
    records: tuple[RouteRecord, ...],
    *,
    num_experts: int,
    capacity: int,
) -> CapacityReport:
    """Accept routes up to capacity per expert and drop later overflow routes."""
    todo("apply_capacity")


def imbalance_ratio(loads: tuple[int, ...]) -> float:
    """Return max(loads) divided by mean(loads), rounded to six decimals."""
    todo("imbalance_ratio")


def teaching_scores() -> list[list[float]]:
    """Return the fixed four-token score matrix used by the chapter exercise."""
    return [
        [0.10, 0.70, 0.15, 0.05],
        [0.50, 0.20, 0.10, 0.20],
        [0.05, 0.15, 0.35, 0.45],
        [0.40, 0.30, 0.20, 0.10],
    ]


def main() -> None:
    print(
        "Fill the TODOs, then compare this output with "
        "moe_routing_capacity_solution.py."
    )


if __name__ == "__main__":
    main()
