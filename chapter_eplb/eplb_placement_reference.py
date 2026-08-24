#!/usr/bin/env python3
"""Dependency-free EPLB redundant-expert and placement reference."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True)
class Replica:
    physical_slot: int
    logical_expert: int
    replica_rank: int
    modeled_load: float


@dataclass(frozen=True)
class Placement:
    devices: tuple[tuple[int, ...], ...]
    device_loads: tuple[float, ...]
    phy2log: tuple[int, ...]
    log2phy: tuple[tuple[int, ...], ...]
    logcnt: tuple[int, ...]


def validate_loads(loads: Sequence[float]) -> tuple[float, ...]:
    values = tuple(float(load) for load in loads)
    if not values or any(not math.isfinite(load) or load < 0 for load in values):
        raise ValueError("logical loads must be nonempty, finite, and non-negative")
    if sum(values) <= 0:
        raise ValueError("logical loads must contain positive total work")
    return values


def allocate_replica_counts(
    logical_loads: Sequence[float], physical_slots: int
) -> tuple[int, ...]:
    """Add replicas by maximum modeled load per current copy."""

    loads = validate_loads(logical_loads)
    if physical_slots < len(loads):
        raise ValueError("physical_slots must provide at least one copy per expert")
    counts = [1] * len(loads)
    for _ in range(physical_slots - len(loads)):
        expert = min(
            range(len(loads)),
            key=lambda index: (-loads[index] / counts[index], index),
        )
        counts[expert] += 1
    return tuple(counts)


def build_replicas(
    logical_loads: Sequence[float], replica_counts: Sequence[int]
) -> tuple[Replica, ...]:
    loads = validate_loads(logical_loads)
    counts = tuple(replica_counts)
    if len(counts) != len(loads) or any(count <= 0 for count in counts):
        raise ValueError("replica_counts must contain one positive count per expert")
    replicas: list[Replica] = []
    for logical_expert, (load, count) in enumerate(zip(loads, counts, strict=True)):
        for replica_rank in range(count):
            replicas.append(
                Replica(
                    physical_slot=len(replicas),
                    logical_expert=logical_expert,
                    replica_rank=replica_rank,
                    modeled_load=load / count,
                )
            )
    return tuple(replicas)


def balanced_pack(
    replicas: Sequence[Replica], num_devices: int
) -> tuple[tuple[int, ...], ...]:
    """Greedily pack descending weights with equal device capacity."""

    if num_devices <= 0 or not replicas:
        raise ValueError("num_devices and replica inventory must be positive")
    if len(replicas) % num_devices != 0:
        raise ValueError("replica count must divide evenly across devices")
    capacity = len(replicas) // num_devices
    assignments: list[list[int]] = [[] for _ in range(num_devices)]
    loads = [0.0] * num_devices
    ordered = sorted(
        replicas,
        key=lambda replica: (-replica.modeled_load, replica.physical_slot),
    )
    for replica in ordered:
        eligible = [
            device
            for device in range(num_devices)
            if len(assignments[device]) < capacity
        ]
        device = min(eligible, key=lambda index: (loads[index], index))
        assignments[device].append(replica.physical_slot)
        loads[device] += replica.modeled_load
    return tuple(tuple(slots) for slots in assignments)


def build_placement(
    logical_loads: Sequence[float], physical_slots: int, num_devices: int
) -> tuple[tuple[Replica, ...], Placement]:
    counts = allocate_replica_counts(logical_loads, physical_slots)
    replicas = build_replicas(logical_loads, counts)
    devices = balanced_pack(replicas, num_devices)
    by_slot = {replica.physical_slot: replica for replica in replicas}
    device_loads = tuple(
        math.fsum(by_slot[slot].modeled_load for slot in slots) for slots in devices
    )
    phy2log = tuple(replica.logical_expert for replica in replicas)
    log2phy = tuple(
        tuple(
            replica.physical_slot
            for replica in replicas
            if replica.logical_expert == logical_expert
        )
        for logical_expert in range(len(counts))
    )
    placement = Placement(
        devices=devices,
        device_loads=device_loads,
        phy2log=phy2log,
        log2phy=log2phy,
        logcnt=counts,
    )
    validate_placement(placement)
    return replicas, placement


def validate_placement(placement: Placement) -> None:
    listed_slots = [slot for device in placement.devices for slot in device]
    expected_slots = list(range(len(placement.phy2log)))
    if sorted(listed_slots) != expected_slots:
        raise ValueError("every physical slot must appear on exactly one device")
    inverse_slots = [slot for slots in placement.log2phy for slot in slots]
    if sorted(inverse_slots) != expected_slots:
        raise ValueError("inverse map must contain every physical slot exactly once")
    if len(placement.log2phy) != len(placement.logcnt):
        raise ValueError("inverse map and replica counts must have equal width")
    for logical_expert, (slots, count) in enumerate(
        zip(placement.log2phy, placement.logcnt, strict=True)
    ):
        if len(slots) != count:
            raise ValueError("inverse map length must equal the replica count")
        if any(placement.phy2log[slot] != logical_expert for slot in slots):
            raise ValueError("inverse placement entry does not map back to its expert")


def balance_metrics(device_loads: Sequence[float]) -> dict[str, float]:
    loads = validate_loads(device_loads)
    mean = math.fsum(loads) / len(loads)
    variance = math.fsum((load - mean) ** 2 for load in loads) / len(loads)
    return {
        "maximum": max(loads),
        "mean": mean,
        "max_over_mean": max(loads) / mean,
        "coefficient_of_variation": math.sqrt(variance) / mean,
    }


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    replicas, placement = build_placement(
        case["logical_loads"], int(case["physical_slots"]), int(case["devices"])
    )
    return {
        "replicas": [asdict(replica) for replica in replicas],
        "placement": asdict(placement),
        "balance": balance_metrics(placement.device_loads),
        "interpretation_limit": "modeled greedy placement, not runtime migration",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("placement fixture must contain an object")
    return value


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "placement_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))
