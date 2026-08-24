"""Starter scaffold for the pipeline schedule exercise."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Action:
    phase: str
    stage: int
    microbatch: int
    slot: int


def dependencies(action: Action, stages: int) -> list[tuple[str, int, int]]:
    """Return the actions that must complete in an earlier slot."""

    raise NotImplementedError("encode forward, backward-input, and weight dependencies")


def bubble_fraction(stages: int, window_slots: int, useful_actions: int) -> float:
    """Return idle stage-slots divided by the declared stage-slot budget."""

    raise NotImplementedError("state the window before counting idle cells")
