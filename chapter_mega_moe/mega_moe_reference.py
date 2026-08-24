"""Logical Mega MoE output and lifecycle checks.

This module deliberately models semantic identities, not GPU execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp
from typing import Iterable


@dataclass(frozen=True)
class Route:
    """One retained token-to-expert route."""

    source_rank: int
    token_index: int
    route_index: int
    expert: int
    weight: float


@dataclass(frozen=True)
class Expert:
    """Scalar two-linear expert used by the dependency-free fixture."""

    gate_scale: float
    up_scale: float
    down_scale: float

    def evaluate(self, value: float) -> float:
        gate = value * self.gate_scale
        up = value * self.up_scale
        silu_gate = gate / (1.0 + exp(-gate))
        return self.down_scale * silu_gate * up


class ContributionLedger:
    """Route-indexed combine state with exactly-once publication."""

    def __init__(self, expected_routes: dict[int, int]) -> None:
        self._expected_routes = expected_routes
        self._values: dict[tuple[int, int], float] = {}

    def publish(self, token_index: int, route_index: int, value: float) -> None:
        key = (token_index, route_index)
        if key in self._values:
            raise ValueError(f"duplicate contribution for token/route {key}")
        self._values[key] = value

    def combine(self, token_index: int) -> float:
        expected = self._expected_routes[token_index]
        keys = [(token_index, route_index) for route_index in range(expected)]
        missing = [key for key in keys if key not in self._values]
        if missing:
            raise ValueError(f"missing route contribution(s): {missing}")
        return sum(self._values[key] for key in keys)


class PoolSlot:
    """One reusable physical slot protected by a live generation."""

    def __init__(self) -> None:
        self._live_generation: int | None = None

    def acquire(self, generation: int) -> None:
        if self._live_generation is not None:
            raise ValueError(
                f"early pool reuse: generation {self._live_generation} is still live"
            )
        self._live_generation = generation

    def release(self, generation: int) -> None:
        if self._live_generation != generation:
            raise ValueError(
                f"release generation {generation} does not own the pool slot"
            )
        self._live_generation = None


class BarrierGeneration:
    """Minimal generation check for rank arrivals."""

    def __init__(self, generation: int, num_ranks: int) -> None:
        self.generation = generation
        self.num_ranks = num_ranks
        self._arrivals: set[int] = set()

    def arrive(self, rank: int, generation: int) -> None:
        if generation != self.generation:
            raise ValueError(
                f"stale barrier generation {generation}; expected {self.generation}"
            )
        if rank in self._arrivals:
            raise ValueError(f"duplicate barrier arrival from rank {rank}")
        self._arrivals.add(rank)

    @property
    def complete(self) -> bool:
        return len(self._arrivals) == self.num_ranks


def six_token_fixture() -> tuple[list[float], list[Route], dict[int, Expert]]:
    """Return the chapter's six-token, three-active-expert fixture."""

    tokens = [0.5, -0.75, 1.0, 1.25, -0.5, 0.8]
    route_experts = [
        (0, 2),
        (1, 0),
        (0, 1),
        (2, 0),
        (1, 0),
        (2, 1),
    ]
    route_weights = [
        (0.6, 0.4),
        (0.55, 0.45),
        (0.7, 0.3),
        (0.65, 0.35),
        (0.25, 0.75),
        (0.8, 0.2),
    ]
    source_ranks = [0, 0, 1, 1, 2, 2]
    routes = [
        Route(source_ranks[token_index], token_index, route_index, expert, weight)
        for token_index, experts in enumerate(route_experts)
        for route_index, (expert, weight) in enumerate(
            zip(experts, route_weights[token_index], strict=True)
        )
    ]
    expert_table = {
        0: Expert(0.8, 1.1, 0.9),
        1: Expert(1.2, 0.7, 1.05),
        2: Expert(0.6, 1.3, 0.75),
    }
    return tokens, routes, expert_table


def _expected_route_counts(routes: Iterable[Route]) -> dict[int, int]:
    counts: dict[int, int] = {}
    for route in routes:
        counts[route.token_index] = max(
            counts.get(route.token_index, 0),
            route.route_index + 1,
        )
    return counts


def _route_contribution(
    tokens: list[float],
    route: Route,
    experts: dict[int, Expert],
) -> float:
    return route.weight * experts[route.expert].evaluate(tokens[route.token_index])


def modular_reference(
    tokens: list[float],
    routes: list[Route],
    experts: dict[int, Expert],
) -> list[float]:
    """Evaluate routes in source-token order, then combine."""

    ledger = ContributionLedger(_expected_route_counts(routes))
    for route in routes:
        ledger.publish(
            route.token_index,
            route.route_index,
            _route_contribution(tokens, route, experts),
        )
    return [ledger.combine(token_index) for token_index in range(len(tokens))]


def fused_schedule_reference(
    tokens: list[float],
    routes: list[Route],
    experts: dict[int, Expert],
) -> list[float]:
    """Evaluate the same routes in owner/expert order, then restore token order."""

    ledger = ContributionLedger(_expected_route_counts(routes))
    scheduled_routes = sorted(
        routes,
        key=lambda route: (route.expert, route.source_rank, route.token_index),
        reverse=True,
    )
    for route in scheduled_routes:
        ledger.publish(
            route.token_index,
            route.route_index,
            _route_contribution(tokens, route, experts),
        )
    return [ledger.combine(token_index) for token_index in range(len(tokens))]
