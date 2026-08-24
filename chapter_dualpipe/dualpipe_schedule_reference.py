#!/usr/bin/env python3
"""Dependency-free pipeline schedule builder and checker."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class Action:
    phase: str
    stage: int
    microbatch: int
    slot: int


@dataclass(frozen=True)
class ScheduleReport:
    stages: int
    window_slots: int
    useful_stage_slots: int
    idle_stage_slots: int
    bubble_fraction: float
    maximum_live_activations: int


def action_key(action: Action) -> tuple[str, int, int]:
    return action.phase, action.stage, action.microbatch


def dependencies(action: Action, stages: int) -> tuple[tuple[str, int, int], ...]:
    if action.phase == "F":
        return (
            () if action.stage == 0 else (("F", action.stage - 1, action.microbatch),)
        )
    if action.phase == "B":
        requirements = [("F", action.stage, action.microbatch)]
        if action.stage < stages - 1:
            requirements.append(("B", action.stage + 1, action.microbatch))
        return tuple(requirements)
    if action.phase == "W":
        return (("B", action.stage, action.microbatch),)
    raise ValueError(f"unsupported schedule phase {action.phase!r}")


def validate_action(action: Action, stages: int) -> None:
    if action.phase not in {"F", "B", "W"}:
        raise ValueError(f"unsupported schedule phase {action.phase!r}")
    if stages <= 0 or not 0 <= action.stage < stages:
        raise ValueError("action stage is outside the pipeline")
    if action.microbatch < 0 or action.slot < 0:
        raise ValueError("microbatch and slot identifiers must be non-negative")


def maximum_live_activations(actions: Iterable[Action]) -> int:
    live: set[tuple[int, int]] = set()
    maximum = 0
    by_slot: dict[int, list[Action]] = {}
    for action in actions:
        by_slot.setdefault(action.slot, []).append(action)
    for slot in sorted(by_slot):
        for action in sorted(by_slot[slot], key=lambda item: (item.stage, item.phase)):
            identity = (action.stage, action.microbatch)
            if action.phase == "F":
                live.add(identity)
            elif action.phase == "B":
                live.discard(identity)
        maximum = max(maximum, len(live))
    return maximum


def audit_schedule(actions: Iterable[Action], stages: int) -> ScheduleReport:
    ordered = sorted(
        actions, key=lambda action: (action.slot, action.stage, action.phase)
    )
    if not ordered:
        raise ValueError("schedule must contain at least one action")
    occupied_cells: set[tuple[int, int]] = set()
    logical_actions: set[tuple[str, int, int]] = set()
    completion_slots: dict[tuple[str, int, int], int] = {}
    for action in ordered:
        validate_action(action, stages)
        cell = (action.slot, action.stage)
        if cell in occupied_cells:
            raise ValueError(
                f"stage {action.stage} has multiple actions in slot {action.slot}"
            )
        key = action_key(action)
        if key in logical_actions:
            raise ValueError(f"duplicate logical action {key}")
        for dependency in dependencies(action, stages):
            dependency_slot = completion_slots.get(dependency)
            if dependency_slot is None or dependency_slot >= action.slot:
                raise ValueError(f"action {key} precedes dependency {dependency}")
        occupied_cells.add(cell)
        logical_actions.add(key)
        completion_slots[key] = action.slot
    required_actions = {
        (phase, stage, microbatch)
        for microbatch in {action.microbatch for action in ordered}
        for stage in range(stages)
        for phase in ("F", "B")
    }
    missing_actions = sorted(required_actions - logical_actions)
    if missing_actions:
        raise ValueError(
            f"schedule has unfinished forward/backward actions: {missing_actions}"
        )
    window_slots = max(action.slot for action in ordered) + 1
    useful = len(ordered)
    idle = stages * window_slots - useful
    return ScheduleReport(
        stages=stages,
        window_slots=window_slots,
        useful_stage_slots=useful,
        idle_stage_slots=idle,
        bubble_fraction=idle / (stages * window_slots),
        maximum_live_activations=maximum_live_activations(ordered),
    )


def build_fill_drain_schedule(stages: int, microbatches: int) -> tuple[Action, ...]:
    """Build all forward chunks followed by reverse backward chunks."""

    if stages <= 0 or microbatches <= 0:
        raise ValueError("stages and microbatches must be positive")
    actions: list[Action] = []
    for microbatch in range(microbatches):
        for stage in range(stages):
            actions.append(Action("F", stage, microbatch, microbatch + stage))
    backward_start = microbatches + stages - 1
    for microbatch in reversed(range(microbatches)):
        for stage in reversed(range(stages)):
            slot = (
                backward_start + (microbatches - 1 - microbatch) + (stages - 1 - stage)
            )
            actions.append(Action("B", stage, microbatch, slot))
    return tuple(actions)


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    stages = int(case["stages"])
    microbatches = int(case["microbatches"])
    actions = build_fill_drain_schedule(stages, microbatches)
    report = audit_schedule(actions, stages)
    return {
        "schedule": [
            asdict(action)
            for action in sorted(actions, key=lambda item: (item.slot, item.stage))
        ],
        "metrics": {
            "stages": report.stages,
            "window_slots": report.window_slots,
            "useful_stage_slots": report.useful_stage_slots,
            "idle_stage_slots": report.idle_stage_slots,
            "bubble_fraction": report.bubble_fraction,
            "maximum_live_activations": report.maximum_live_activations,
        },
        "interpretation_limit": "abstract schedule cells, not measured overlap",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("schedule fixture must contain an object")
    return value


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "schedule_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))
