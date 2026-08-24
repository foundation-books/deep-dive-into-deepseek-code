#!/usr/bin/env python3
"""Dependency-free TileKernels-style MoE route-map reference."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence, cast


def _matrix_width(rows: Sequence[Sequence[object]], name: str) -> int:
    if not rows or not rows[0]:
        raise ValueError(f"{name} must be a nonempty matrix")
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError(f"{name} rows must have equal width")
    return width


def aligned_segment_size(valid_routes: int, alignment: int) -> int:
    """Round one nonempty expert segment up to its alignment."""

    if valid_routes < 0 or alignment <= 0:
        raise ValueError("route count must be non-negative and alignment positive")
    if valid_routes == 0:
        return 0
    return ((valid_routes + alignment - 1) // alignment) * alignment


def build_fused_maps(
    topk_idx: Sequence[Sequence[int]], num_experts: int, alignment: int
) -> dict[str, object]:
    """Build aligned expert-major maps while retaining route identity."""

    width = _matrix_width(topk_idx, "topk_idx")
    if num_experts <= 0 or alignment <= 0:
        raise ValueError("expert count and alignment must be positive")
    slots_by_expert: list[list[tuple[int, int]]] = [[] for _ in range(num_experts)]
    for token, row in enumerate(topk_idx):
        for slot, expert in enumerate(row):
            if expert < -1 or expert >= num_experts:
                raise ValueError("expert identifier is outside the declared range")
            if expert >= 0:
                slots_by_expert[expert].append((token, slot))

    token_slot_to_pos = [[-1] * width for _ in topk_idx]
    pos_to_token: list[int] = []
    pos_to_slot: list[int] = []
    pos_to_expert: list[int] = []
    segments: list[dict[str, int]] = []
    for expert, slots in enumerate(slots_by_expert):
        start = len(pos_to_token)
        size = aligned_segment_size(len(slots), alignment)
        for token, slot in slots:
            position = len(pos_to_token)
            token_slot_to_pos[token][slot] = position
            pos_to_token.append(token)
            pos_to_slot.append(slot)
            pos_to_expert.append(expert)
        for _ in range(size - len(slots)):
            pos_to_token.append(-1)
            pos_to_slot.append(-1)
            pos_to_expert.append(expert)
        segments.append(
            {"expert": expert, "start": start, "end": start + size, "valid": len(slots)}
        )
    maps = {
        "token_slot_to_pos": token_slot_to_pos,
        "pos_to_token": pos_to_token,
        "pos_to_slot": pos_to_slot,
        "pos_to_expert": pos_to_expert,
        "segments": segments,
    }
    validate_route_identity(topk_idx, maps)
    return maps


def _validated_route_maps(
    maps: Mapping[str, object],
) -> tuple[list[list[int]], list[int], list[int], list[int]]:
    """Validate route-map containers and return their typed views."""

    forward = maps.get("token_slot_to_pos")
    pos_to_token = maps.get("pos_to_token")
    pos_to_slot = maps.get("pos_to_slot")
    pos_to_expert = maps.get("pos_to_expert")
    if (
        not isinstance(forward, list)
        or not isinstance(pos_to_token, list)
        or not isinstance(pos_to_slot, list)
        or not isinstance(pos_to_expert, list)
    ):
        raise ValueError("route maps have invalid container types")
    if not (len(pos_to_token) == len(pos_to_slot) == len(pos_to_expert)):
        raise ValueError("inverse route maps must have equal lengths")
    return (
        cast(list[list[int]], forward),
        cast(list[int], pos_to_token),
        cast(list[int], pos_to_slot),
        cast(list[int], pos_to_expert),
    )


def _validated_route_position(
    position: int,
    *,
    token: int,
    slot: int,
    expert: int,
    seen: set[int],
    pos_to_token: Sequence[int],
    pos_to_slot: Sequence[int],
    pos_to_expert: Sequence[int],
) -> int | None:
    """Validate one forward/inverse route-map relation."""

    if expert < 0:
        if position != -1:
            raise ValueError("invalid route acquired a fused position")
        return None
    if position in seen or not 0 <= position < len(pos_to_token):
        raise ValueError("valid route position is missing, duplicated, or out of range")
    if (
        pos_to_token[position] != token
        or pos_to_slot[position] != slot
        or pos_to_expert[position] != expert
    ):
        raise ValueError("inverse maps do not preserve route identity")
    return position


def validate_route_identity(
    topk_idx: Sequence[Sequence[int]], maps: Mapping[str, object]
) -> None:
    """Require every valid route slot to round-trip through the inverse maps."""

    forward, pos_to_token, pos_to_slot, pos_to_expert = _validated_route_maps(maps)
    seen: set[int] = set()
    for token, row in enumerate(topk_idx):
        if token >= len(forward) or not isinstance(forward[token], list):
            raise ValueError("forward map shape does not match routes")
        for slot, expert in enumerate(row):
            position = forward[token][slot]
            valid_position = _validated_route_position(
                position,
                token=token,
                slot=slot,
                expert=expert,
                seen=seen,
                pos_to_token=pos_to_token,
                pos_to_slot=pos_to_slot,
                pos_to_expert=pos_to_expert,
            )
            if valid_position is not None:
                seen.add(valid_position)
    for position, token in enumerate(pos_to_token):
        if position not in seen and (token != -1 or pos_to_slot[position] != -1):
            raise ValueError("padding position carries semantic route identity")


def expand_token_rows(
    token_rows: Sequence[Sequence[float]], maps: Mapping[str, object]
) -> list[list[float]]:
    """Copy origin-token rows into semantic fused positions and clear padding."""

    width = _matrix_width(token_rows, "token_rows")
    pos_to_token = maps.get("pos_to_token")
    if not isinstance(pos_to_token, list):
        raise ValueError("pos_to_token must be a list")
    expanded: list[list[float]] = []
    for token in pos_to_token:
        if not isinstance(token, int) or token >= len(token_rows):
            raise ValueError("pos_to_token contains an out-of-range token")
        expanded.append([0.0] * width if token < 0 else list(token_rows[token]))
    return expanded


def simulate_expert_rows(
    expanded: Sequence[Sequence[float]], maps: Mapping[str, object]
) -> list[list[float]]:
    """Apply a deterministic expert-specific factor to semantic rows."""

    pos_to_token = maps.get("pos_to_token")
    pos_to_expert = maps.get("pos_to_expert")
    if not isinstance(pos_to_token, list) or not isinstance(pos_to_expert, list):
        raise ValueError("inverse maps must be lists")
    if len(expanded) != len(pos_to_token) or len(expanded) != len(pos_to_expert):
        raise ValueError("expanded rows and inverse maps must align")
    return [
        [0.0 for _ in row]
        if pos_to_token[position] < 0
        else [float(value) * (pos_to_expert[position] + 1) for value in row]
        for position, row in enumerate(expanded)
    ]


def reduce_to_token_order(
    expert_rows: Sequence[Sequence[float]],
    topk_idx: Sequence[Sequence[int]],
    route_weights: Sequence[Sequence[float]],
    maps: Mapping[str, object],
) -> list[list[float]]:
    """Reduce verified expert-major rows back into token order."""

    validate_route_identity(topk_idx, maps)
    row_width = _matrix_width(expert_rows, "expert_rows")
    if _matrix_width(route_weights, "route_weights") != _matrix_width(
        topk_idx, "topk_idx"
    ):
        raise ValueError("route weights must match top-k shape")
    if len(route_weights) != len(topk_idx):
        raise ValueError("route weights must match token count")
    forward = maps["token_slot_to_pos"]
    if not isinstance(forward, list):
        raise ValueError("forward map must be a list")
    output = [[0.0] * row_width for _ in topk_idx]
    for token, experts in enumerate(topk_idx):
        for slot, expert in enumerate(experts):
            weight = route_weights[token][slot]
            if not isinstance(weight, (int, float)) or weight < 0:
                raise ValueError("route weights must be non-negative numbers")
            position = forward[token][slot]
            if expert < 0:
                if weight != 0:
                    raise ValueError("invalid route slots must have zero weight")
                continue
            for column, value in enumerate(expert_rows[position]):
                output[token][column] += float(weight) * float(value)
    return output


def build_report(case: Mapping[str, object]) -> dict[str, object]:
    """Build the fixed map, expansion, expert, and reduction trace."""

    topk = case.get("topk_idx")
    weights = case.get("route_weights")
    rows = case.get("token_rows")
    experts = case.get("num_experts")
    alignment = case.get("alignment")
    if (
        not isinstance(topk, list)
        or not isinstance(weights, list)
        or not isinstance(rows, list)
    ):
        raise ValueError("topk_idx, route_weights, and token_rows must be lists")
    if not isinstance(experts, int) or not isinstance(alignment, int):
        raise ValueError("num_experts and alignment must be integers")
    topk_rows = cast(list[list[int]], topk)
    weight_rows = cast(list[list[float]], weights)
    token_rows = cast(list[list[float]], rows)
    maps = build_fused_maps(topk_rows, experts, alignment)
    expanded = expand_token_rows(token_rows, maps)
    expert_rows = simulate_expert_rows(expanded, maps)
    output = reduce_to_token_order(expert_rows, topk_rows, weight_rows, maps)
    return {
        "maps": maps,
        "expanded_rows": expanded,
        "expert_rows": expert_rows,
        "token_order_output": output,
        "interpretation_limit": "CPU map oracle, not TileLang or GPU execution",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value
