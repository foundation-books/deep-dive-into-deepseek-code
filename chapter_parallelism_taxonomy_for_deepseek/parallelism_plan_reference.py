#!/usr/bin/env python3
"""Dependency-free rank ownership and collective buffer-volume reference."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Sequence


def rank_coordinates(
    world_size: int, axes: dict[str, int]
) -> tuple[dict[str, int], ...]:
    if world_size <= 0 or not axes:
        raise ValueError("world_size and independent axes must be positive")
    axis_items = tuple((name, int(degree)) for name, degree in axes.items())
    if any(not name or degree <= 0 for name, degree in axis_items):
        raise ValueError("axis names and degrees must be positive")
    if math.prod(degree for _, degree in axis_items) != world_size:
        raise ValueError("independent axis product must equal world_size")
    coordinates: list[dict[str, int]] = []
    for rank in range(world_size):
        remaining = rank
        coordinate: dict[str, int] = {"rank": rank}
        for name, degree in reversed(axis_items):
            coordinate[name] = remaining % degree
            remaining //= degree
        coordinates.append(coordinate)
    return tuple(coordinates)


def validate_group_family(
    world_size: int, name: str, groups: Sequence[Sequence[int]]
) -> tuple[tuple[int, ...], ...]:
    normalized = tuple(tuple(int(rank) for rank in group) for group in groups)
    if not normalized or any(not group for group in normalized):
        raise ValueError(f"group family {name!r} must not be empty")
    widths = {len(group) for group in normalized}
    if len(widths) != 1:
        raise ValueError(f"group family {name!r} must have equal-width groups")
    flat = [rank for group in normalized for rank in group]
    if sorted(flat) != list(range(world_size)):
        raise ValueError(f"group family {name!r} must partition all ranks once")
    return normalized


def validate_coordinate_groups(
    coordinates: Sequence[dict[str, int]],
    axes: dict[str, int],
    groups: dict[str, tuple[tuple[int, ...], ...]],
) -> None:
    by_rank = {coordinate["rank"]: coordinate for coordinate in coordinates}
    for axis, degree in axes.items():
        if axis not in groups:
            raise ValueError(f"independent axis {axis!r} needs a group family")
        for group in groups[axis]:
            if len(group) != degree:
                raise ValueError(f"group family {axis!r} has the wrong width")
            axis_values = {by_rank[rank][axis] for rank in group}
            if axis_values != set(range(degree)):
                raise ValueError(f"group family {axis!r} does not vary its axis")
            for other_axis in axes:
                if other_axis == axis:
                    continue
                values = {by_rank[rank][other_axis] for rank in group}
                if len(values) != 1:
                    raise ValueError(
                        f"group family {axis!r} changes coordinate {other_axis!r}"
                    )


def shard_ownership(
    spec: dict[str, Any], groups: dict[str, tuple[tuple[int, ...], ...]]
) -> dict[str, Any]:
    total_units = int(spec["total_units"])
    group_name = str(spec["group_family"])
    group_index = int(spec["group_index"])
    if total_units <= 0 or group_name not in groups:
        raise ValueError("sharded object needs positive units and a known group")
    family = groups[group_name]
    if group_index < 0 or group_index >= len(family):
        raise ValueError("group_index is outside the group family")
    participants = family[group_index]
    if total_units % len(participants):
        raise ValueError("object units must divide evenly across the owning group")
    units_per_rank = total_units // len(participants)
    return {
        "name": str(spec["name"]),
        "group_family": group_name,
        "participants": participants,
        "total_units": total_units,
        "units_per_rank": units_per_rank,
        "owners": tuple(
            {
                "rank": rank,
                "start": slot * units_per_rank,
                "stop": (slot + 1) * units_per_rank,
            }
            for slot, rank in enumerate(participants)
        ),
    }


def collective_volume(spec: dict[str, Any]) -> dict[str, Any]:
    operation = str(spec["operation"])
    participants = tuple(int(rank) for rank in spec["participants"])
    bytes_per_rank = int(spec["bytes_per_rank"])
    if len(participants) < 2 or len(set(participants)) != len(participants):
        raise ValueError(
            "collective participants must be unique and have size at least two"
        )
    if bytes_per_rank <= 0:
        raise ValueError("bytes_per_rank must be positive")
    participant_count = len(participants)
    input_total = participant_count * bytes_per_rank
    if operation == "all_gather":
        output_per_rank = input_total
    elif operation in {"all_reduce", "all_to_all"}:
        output_per_rank = bytes_per_rank
    elif operation == "reduce_scatter":
        if bytes_per_rank % participant_count:
            raise ValueError("reduce_scatter input must divide across participants")
        output_per_rank = bytes_per_rank // participant_count
    else:
        raise ValueError(f"unsupported collective {operation!r}")
    return {
        "name": str(spec["name"]),
        "operation": operation,
        "participants": participants,
        "bytes_per_rank_input": bytes_per_rank,
        "aggregate_input_bytes": input_total,
        "bytes_per_rank_output": output_per_rank,
        "aggregate_output_bytes": participant_count * output_per_rank,
        "volume_kind": "logical buffers, not physical network traffic",
    }


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    world_size = int(case["world_size"])
    coordinates = rank_coordinates(world_size, case["independent_axes"])
    groups = {
        name: validate_group_family(world_size, name, family)
        for name, family in case["group_families"].items()
    }
    validate_coordinate_groups(coordinates, case["independent_axes"], groups)
    overlapping = {
        name: int(value) for name, value in case["overlapping_degrees"].items()
    }
    for name, degree in overlapping.items():
        if name not in groups or any(len(group) != degree for group in groups[name]):
            raise ValueError(f"overlapping degree {name!r} does not match its groups")
    shards = tuple(shard_ownership(spec, groups) for spec in case["sharded_objects"])
    collectives = tuple(collective_volume(spec) for spec in case["collectives"])
    for collective, spec in zip(collectives, case["collectives"], strict=True):
        family_name = str(spec["group_family"])
        if tuple(collective["participants"]) not in groups.get(family_name, ()):
            raise ValueError(
                "collective participants do not match the declared group family"
            )
    return {
        "world_size": world_size,
        "independent_axes": case["independent_axes"],
        "overlapping_degrees": overlapping,
        "coordinates": coordinates,
        "group_families": groups,
        "sharded_objects": shards,
        "collectives": collectives,
        "interpretation_limit": "teaching ownership plan, not a production topology",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("parallelism fixture must contain an object")
    return value


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "parallelism_plan_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
