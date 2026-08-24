#!/usr/bin/env python3
"""Reference formulas for the DeepSeekMoE routing-capacity lab."""

from __future__ import annotations

from dataclasses import dataclass
import math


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


def require_positive_int(name: str, value: int) -> None:
    if value <= 0:
        raise ValueError(f"{name} must be positive")


def require_nonnegative_int(name: str, value: int) -> None:
    if value < 0:
        raise ValueError(f"{name} must be nonnegative")


def validate_expert_id(expert_id: int, num_experts: int) -> None:
    if expert_id < 0 or expert_id >= num_experts:
        raise ValueError(f"expert_id {expert_id} is outside 0..{num_experts - 1}")


def top_k_indices(scores: list[float], k: int) -> tuple[int, ...]:
    """Return top-k expert ids, breaking score ties by smaller expert id."""
    require_positive_int("k", k)
    if not scores:
        raise ValueError("scores must not be empty")
    if any(not math.isfinite(score) for score in scores):
        raise ValueError("scores must contain only finite values")
    if k > len(scores):
        raise ValueError("k must not exceed the number of experts")
    ranked = sorted(
        range(len(scores)),
        key=lambda expert_id: (-scores[expert_id], expert_id),
    )
    return tuple(ranked[:k])


def route_weights(
    scores: list[float], selected_experts: tuple[int, ...]
) -> tuple[float, ...]:
    """Return normalized route weights for selected experts."""
    if not selected_experts:
        raise ValueError("selected_experts must not be empty")
    if any(not math.isfinite(score) for score in scores):
        raise ValueError("scores must contain only finite values")
    for expert_id in selected_experts:
        validate_expert_id(expert_id, len(scores))

    selected_scores = [scores[expert_id] for expert_id in selected_experts]
    if any(score < 0 for score in selected_scores):
        raise ValueError("selected expert scores must be nonnegative")
    total = sum(selected_scores)
    if total <= 0:
        raise ValueError("selected expert scores must have positive sum")
    return tuple(score / total for score in selected_scores)


def route_tokens(score_matrix: list[list[float]], k: int) -> tuple[RouteRecord, ...]:
    """Convert a token-by-expert score matrix into route records."""
    require_positive_int("k", k)
    if not score_matrix:
        return ()
    num_experts = len(score_matrix[0])
    require_positive_int("num_experts", num_experts)

    records: list[RouteRecord] = []
    for token_id, scores in enumerate(score_matrix):
        if len(scores) != num_experts:
            raise ValueError("score_matrix rows must have the same length")
        selected = top_k_indices(scores, k)
        weights = route_weights(scores, selected)
        for rank, (expert_id, weight) in enumerate(zip(selected, weights, strict=True)):
            records.append(
                RouteRecord(
                    token_id=token_id,
                    expert_id=expert_id,
                    rank=rank,
                    weight=weight,
                )
            )
    return tuple(records)


def expert_loads(records: tuple[RouteRecord, ...], num_experts: int) -> tuple[int, ...]:
    """Count route records per expert."""
    require_positive_int("num_experts", num_experts)
    loads = [0] * num_experts
    for record in records:
        validate_expert_id(record.expert_id, num_experts)
        loads[record.expert_id] += 1
    return tuple(loads)


def capacity_per_expert(
    *,
    num_tokens: int,
    k: int,
    num_experts: int,
    capacity_factor: float,
) -> int:
    """Return the ceil-average route capacity per expert."""
    require_nonnegative_int("num_tokens", num_tokens)
    require_positive_int("k", k)
    require_positive_int("num_experts", num_experts)
    if capacity_factor <= 0:
        raise ValueError("capacity_factor must be positive")
    if num_tokens == 0:
        return 0
    average_routes = num_tokens * k * capacity_factor / num_experts
    return math.ceil(average_routes)


def apply_capacity(
    records: tuple[RouteRecord, ...],
    *,
    num_experts: int,
    capacity: int,
) -> CapacityReport:
    """Accept routes up to capacity per expert and drop later overflow routes."""
    require_positive_int("num_experts", num_experts)
    require_nonnegative_int("capacity", capacity)

    accepted: list[RouteRecord] = []
    dropped: list[RouteRecord] = []
    loads = [0] * num_experts
    raw_loads = list(expert_loads(records, num_experts))

    for record in records:
        if loads[record.expert_id] < capacity:
            slot = loads[record.expert_id]
            loads[record.expert_id] += 1
            accepted.append(
                RouteRecord(
                    token_id=record.token_id,
                    expert_id=record.expert_id,
                    rank=record.rank,
                    weight=record.weight,
                    slot=slot,
                )
            )
        else:
            dropped.append(record)

    overload_experts = tuple(
        expert_id for expert_id, load in enumerate(raw_loads) if load > capacity
    )
    return CapacityReport(
        accepted=tuple(accepted),
        dropped=tuple(dropped),
        loads=tuple(loads),
        accepted_routes=len(accepted),
        dropped_routes=len(dropped),
        overload_experts=overload_experts,
    )


def imbalance_ratio(loads: tuple[int, ...]) -> float:
    """Return max(loads) divided by mean(loads), rounded to six decimals."""
    if not loads:
        return 0.0
    total = sum(loads)
    if total == 0:
        return 0.0
    mean_load = total / len(loads)
    return round(max(loads) / mean_load, 6)


def teaching_scores() -> list[list[float]]:
    """Return the fixed four-token score matrix used by the chapter exercise."""
    return [
        [0.10, 0.70, 0.15, 0.05],
        [0.50, 0.20, 0.10, 0.20],
        [0.05, 0.15, 0.35, 0.45],
        [0.40, 0.30, 0.20, 0.10],
    ]


def main() -> None:
    records = route_tokens(teaching_scores(), k=2)
    loads = expert_loads(records, num_experts=4)
    capacity = capacity_per_expert(
        num_tokens=len(teaching_scores()),
        k=2,
        num_experts=4,
        capacity_factor=1.0,
    )
    report = apply_capacity(records, num_experts=4, capacity=capacity)
    print(f"loads={loads}")
    print(f"imbalance_ratio={imbalance_ratio(loads)}")
    print(f"capacity={capacity}")
    print(f"dropped_routes={report.dropped_routes}")


if __name__ == "__main__":
    main()
