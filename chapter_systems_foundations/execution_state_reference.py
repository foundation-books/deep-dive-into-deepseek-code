#!/usr/bin/env python3
"""Dependency-free execution ordering and ownership state machine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True)
class ExecutionState:
    owner: str
    phase: str = "owned"
    work_id: str | None = None
    publication_id: str | None = None


@dataclass(frozen=True)
class Transition:
    index: int
    operation: str
    actor: str
    owner: str
    phase: str
    work_id: str | None
    publication_id: str | None


def _require_owner(state: ExecutionState, actor: str) -> None:
    if actor != state.owner:
        raise ValueError(f"actor {actor!r} does not own the resource")


def _apply_publish_or_transfer(
    state: ExecutionState, event: dict[str, Any], operation: str, actor: str
) -> ExecutionState:
    _require_owner(state, actor)
    if operation == "publish":
        if state.phase != "waited":
            raise ValueError("publication requires a completed wait")
        publication_id = str(event["publication_id"])
        if not publication_id:
            raise ValueError("publication_id must not be empty")
        return replace(state, phase="published", publication_id=publication_id)
    if state.phase != "published":
        raise ValueError("ownership transfer requires published state")
    new_owner = str(event["new_owner"])
    if not new_owner or new_owner == state.owner:
        raise ValueError("new_owner must name a different owner")
    return ExecutionState(
        owner=new_owner,
        phase="owned",
        work_id=state.work_id,
        publication_id=state.publication_id,
    )


def apply_event(state: ExecutionState, event: dict[str, Any]) -> ExecutionState:
    operation = str(event["operation"])
    actor = str(event["actor"])
    if operation == "issue":
        _require_owner(state, actor)
        if state.phase != "owned":
            raise ValueError("issue requires idle owned state")
        work_id = str(event["work_id"])
        if not work_id:
            raise ValueError("work_id must not be empty")
        return replace(state, phase="issued", work_id=work_id)
    if operation == "commit":
        _require_owner(state, actor)
        if state.phase != "issued":
            raise ValueError("commit requires issued work")
        return replace(state, phase="committed")
    if operation == "complete":
        if state.phase != "committed":
            raise ValueError("completion requires committed work")
        return replace(state, phase="completed")
    if operation == "wait":
        _require_owner(state, actor)
        if state.phase != "completed":
            raise ValueError("wait requires completed work")
        return replace(state, phase="waited")
    if operation in {"publish", "transfer"}:
        return _apply_publish_or_transfer(state, event, operation, actor)
    raise ValueError(f"unsupported operation {operation!r}")


def replay_events(owner: str, events: Sequence[dict[str, Any]]) -> dict[str, Any]:
    if not owner:
        raise ValueError("initial owner must not be empty")
    if not events:
        raise ValueError("events must not be empty")
    state = ExecutionState(owner=owner)
    transitions: list[Transition] = []
    for index, event in enumerate(events):
        state = apply_event(state, event)
        transitions.append(
            Transition(
                index=index,
                operation=str(event["operation"]),
                actor=str(event["actor"]),
                owner=state.owner,
                phase=state.phase,
                work_id=state.work_id,
                publication_id=state.publication_id,
            )
        )
    return {
        "transitions": [asdict(transition) for transition in transitions],
        "final_state": asdict(state),
        "interpretation_limit": "ordering oracle, not CUDA or distributed execution",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("execution-state fixture must contain an object")
    return value


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    return replay_events(str(case["initial_owner"]), case["events"])


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "execution_state_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
