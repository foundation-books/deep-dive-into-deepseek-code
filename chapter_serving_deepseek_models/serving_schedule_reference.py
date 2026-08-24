#!/usr/bin/env python3
"""Deterministic logical prefill/decode scheduling reference."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise
import json
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True)
class RequestSpec:
    request_id: str
    arrival_tick: int
    prompt_tokens: int
    output_tokens: int
    initially_prefilled: bool = False

    def __post_init__(self) -> None:
        if not self.request_id:
            raise ValueError("request_id must be nonempty")
        if min(self.arrival_tick, self.prompt_tokens, self.output_tokens) < 0:
            raise ValueError("arrival, prompt, and output counts must be non-negative")


@dataclass
class RequestState:
    spec: RequestSpec
    prefilled_tokens: int
    generated_tokens: int = 0
    ready_tick: int | None = None
    token_ticks: list[int] | None = None

    def __post_init__(self) -> None:
        if self.token_ticks is None:
            self.token_ticks = []


def validate_requests(requests: Sequence[RequestSpec]) -> None:
    if not requests:
        raise ValueError("at least one request is required")
    ids = [request.request_id for request in requests]
    if len(ids) != len(set(ids)):
        raise ValueError("request identifiers must be unique")


def new_state(spec: RequestSpec) -> RequestState:
    prefilled = spec.prompt_tokens if spec.initially_prefilled else 0
    ready_tick = spec.arrival_tick if spec.initially_prefilled else None
    if spec.prompt_tokens == 0:
        ready_tick = spec.arrival_tick
    return RequestState(spec=spec, prefilled_tokens=prefilled, ready_tick=ready_tick)


def is_complete(state: RequestState) -> bool:
    return (
        state.prefilled_tokens == state.spec.prompt_tokens
        and state.generated_tokens == state.spec.output_tokens
    )


def decode_events(states: Sequence[RequestState], tick: int) -> list[str]:
    decoded: list[str] = []
    for state in states:
        if state.spec.arrival_tick > tick or state.ready_tick is None:
            continue
        if (
            state.ready_tick > tick
            or state.generated_tokens >= state.spec.output_tokens
        ):
            continue
        state.generated_tokens += 1
        assert state.token_ticks is not None
        state.token_ticks.append(tick)
        decoded.append(state.spec.request_id)
    return decoded


def prefill_event(
    states: Sequence[RequestState], tick: int, chunk_size: int
) -> dict[str, int | str] | None:
    pending = [
        state
        for state in states
        if state.spec.arrival_tick <= tick
        and state.prefilled_tokens < state.spec.prompt_tokens
    ]
    if not pending:
        return None
    state = min(
        pending, key=lambda item: (item.spec.arrival_tick, item.spec.request_id)
    )
    remaining = state.spec.prompt_tokens - state.prefilled_tokens
    consumed = min(chunk_size, remaining)
    state.prefilled_tokens += consumed
    if state.prefilled_tokens == state.spec.prompt_tokens:
        state.ready_tick = tick + 1
    return {
        "request_id": state.spec.request_id,
        "tokens": consumed,
        "prefilled_total": state.prefilled_tokens,
    }


def request_summary(state: RequestState) -> dict[str, Any]:
    ticks = state.token_ticks or []
    first_tick = ticks[0] if ticks else None
    gaps = [later - earlier for earlier, later in pairwise(ticks)]
    return {
        "arrival_tick": state.spec.arrival_tick,
        "first_token_tick": first_tick,
        "time_to_first_token_ticks": (
            None if first_tick is None else first_tick - state.spec.arrival_tick
        ),
        "token_ticks": ticks,
        "inter_token_tick_gaps": gaps,
        "completion_tick": ticks[-1] if ticks else state.ready_tick,
        "prompt_tokens": state.spec.prompt_tokens,
        "output_tokens": state.spec.output_tokens,
    }


def simulate(
    requests: Sequence[RequestSpec], chunk_size: int, *, max_ticks: int = 10000
) -> dict[str, Any]:
    """Run one logical prefill lane and one logical decode lane per tick."""

    validate_requests(requests)
    if chunk_size <= 0 or max_ticks <= 0:
        raise ValueError("chunk_size and max_ticks must be positive")
    states = [new_state(spec) for spec in requests]
    timeline: list[dict[str, Any]] = []
    for tick in range(max_ticks):
        decoded = decode_events(states, tick)
        prefill = prefill_event(states, tick, chunk_size)
        if decoded or prefill is not None:
            timeline.append({"tick": tick, "decode": decoded, "prefill": prefill})
        if all(
            state.spec.arrival_tick <= tick and is_complete(state) for state in states
        ):
            break
    else:
        raise RuntimeError("simulation did not finish within max_ticks")
    return {
        "chunk_size": chunk_size,
        "timeline": timeline,
        "requests": {state.spec.request_id: request_summary(state) for state in states},
        "interpretation_limit": "logical scheduler ticks, not measured time",
    }


def load_case(path: Path) -> tuple[list[RequestSpec], int]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or not isinstance(value.get("requests"), list):
        raise ValueError("schedule fixture must contain a requests list")
    requests = [RequestSpec(**item) for item in value["requests"]]
    return requests, int(value["chunk_size"])


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "two_request_schedule.json"
    request_specs, size = load_case(fixture)
    print(json.dumps(simulate(request_specs, size), indent=2, sort_keys=True))
