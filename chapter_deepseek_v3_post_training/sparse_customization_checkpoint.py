#!/usr/bin/env python3
"""Deterministic accounting checkpoint for sparse-model customization.

The checkpoint models parameter units rather than bytes.  It separates the
parameters updated and saved by a customization policy from the routed expert
applications performed for one token at inference time.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
import math
from typing import Mapping, Sequence


@dataclass(frozen=True)
class ExpertSelection:
    """Selected expert identifiers and their normalized routing mass."""

    experts: tuple[int, ...]
    selected_mass: float


@dataclass(frozen=True)
class PolicyLedger:
    """Parameter-unit accounting for one customization policy."""

    policy: str
    trainable_units: int
    checkpoint_units: int
    loaded_units: int
    note: str


def select_experts(scores: Sequence[float], threshold: float) -> ExpertSelection:
    """Select experts until their cumulative normalized score reaches threshold.

    Ties are resolved by ascending expert identifier.  This mirrors the
    cumulative-mass structure of ESFT's configuration generator while making
    the small example deterministic across Python versions.
    """

    if not scores:
        raise ValueError("scores must contain at least one expert")
    if not 0.0 < threshold <= 1.0:
        raise ValueError("threshold must be in (0, 1]")
    if any(not math.isfinite(score) or score < 0.0 for score in scores):
        raise ValueError("expert scores must be finite and non-negative")

    total = sum(scores)
    if total <= 0.0:
        raise ValueError("expert scores must have positive total mass")

    ranked = sorted(range(len(scores)), key=lambda expert: (-scores[expert], expert))
    selected: list[int] = []
    selected_mass = 0.0
    for expert in ranked:
        selected.append(expert)
        selected_mass += scores[expert] / total
        if selected_mass >= threshold:
            break

    return ExpertSelection(tuple(selected), round(selected_mass, 10))


def select_by_layer(
    layer_scores: Sequence[Sequence[float]], threshold: float
) -> tuple[ExpertSelection, ...]:
    """Apply cumulative-mass selection independently to every MoE layer."""

    if not layer_scores:
        raise ValueError("layer_scores must contain at least one layer")
    width = len(layer_scores[0])
    if width == 0 or any(len(scores) != width for scores in layer_scores):
        raise ValueError("all layers must contain the same positive expert count")
    return tuple(select_experts(scores, threshold) for scores in layer_scores)


def selected_expert_keys(
    selections: Sequence[ExpertSelection], routed_units_per_expert: int
) -> tuple[str, ...]:
    """Return the task-specific routed-expert checkpoint keys."""

    if routed_units_per_expert <= 0:
        raise ValueError("routed_units_per_expert must be positive")
    return tuple(
        f"layers.{layer}.experts.{expert}"
        for layer, selection in enumerate(selections)
        for expert in selection.experts
    )


def build_policy_ledgers(
    *,
    layers: int,
    experts_per_layer: int,
    selected_experts: int,
    non_expert_units: int,
    shared_units_per_layer: int,
    routed_units_per_expert: int,
    adapter_units: int,
) -> tuple[PolicyLedger, ...]:
    """Build policy ledgers for the chapter's parameter-unit comparison."""

    inputs = (
        layers,
        experts_per_layer,
        non_expert_units,
        shared_units_per_layer,
        routed_units_per_expert,
        adapter_units,
    )
    if any(value <= 0 for value in inputs):
        raise ValueError("model and adapter unit counts must be positive")
    maximum_selected = layers * experts_per_layer
    if not 0 < selected_experts <= maximum_selected:
        raise ValueError("selected_experts is outside the model's expert range")

    all_routed = layers * experts_per_layer * routed_units_per_expert
    all_shared = layers * shared_units_per_layer
    base = non_expert_units + all_shared + all_routed
    selected_routed = selected_experts * routed_units_per_expert

    return (
        PolicyLedger(
            "full_sft",
            base,
            base,
            base,
            "All base-model parameter units are updated and saved.",
        ),
        PolicyLedger(
            "lora",
            adapter_units,
            adapter_units,
            base + adapter_units,
            "The frozen base remains loaded; the task checkpoint contains adapters.",
        ),
        PolicyLedger(
            "qlora",
            adapter_units,
            adapter_units,
            base + adapter_units,
            "Same logical ledger as LoRA; base quantization changes bytes, not units.",
        ),
        PolicyLedger(
            "esft_routed_only",
            selected_routed,
            selected_routed,
            base,
            "Only selected routed experts are updated; the full base is loaded.",
        ),
        PolicyLedger(
            "esft_with_shared",
            selected_routed + all_shared,
            selected_routed + all_shared,
            base,
            "Selected routed experts and all shared experts are updated.",
        ),
        PolicyLedger(
            "esft_with_shared_and_non_expert",
            selected_routed + all_shared + non_expert_units,
            selected_routed + all_shared + non_expert_units,
            base,
            "Selected routed, shared, and non-expert modules are updated.",
        ),
    )


TOY_LAYER_SCORES: tuple[tuple[float, ...], ...] = (
    (0.45, 0.30, 0.15, 0.10),
    (0.10, 0.20, 0.50, 0.20),
    (0.25, 0.25, 0.25, 0.25),
)
TOY_THRESHOLD = 0.60
TOY_ROUTER_TOP_K = 2
TOY_NON_EXPERT_UNITS = 40
TOY_SHARED_UNITS_PER_LAYER = 3
TOY_ROUTED_UNITS_PER_EXPERT = 2
TOY_ADAPTER_UNITS = 8


def build_toy_report() -> Mapping[str, object]:
    """Build and validate the fixed report quoted by the manuscript."""

    selections = select_by_layer(TOY_LAYER_SCORES, TOY_THRESHOLD)
    selected_keys = selected_expert_keys(selections, TOY_ROUTED_UNITS_PER_EXPERT)
    ledgers = build_policy_ledgers(
        layers=len(TOY_LAYER_SCORES),
        experts_per_layer=len(TOY_LAYER_SCORES[0]),
        selected_experts=len(selected_keys),
        non_expert_units=TOY_NON_EXPERT_UNITS,
        shared_units_per_layer=TOY_SHARED_UNITS_PER_LAYER,
        routed_units_per_expert=TOY_ROUTED_UNITS_PER_EXPERT,
        adapter_units=TOY_ADAPTER_UNITS,
    )

    for layer, selection in enumerate(selections):
        if any(expert >= len(TOY_LAYER_SCORES[layer]) for expert in selection.experts):
            raise AssertionError(
                "selected expert identifier is not present in its layer"
            )
        if selection.selected_mass < TOY_THRESHOLD:
            raise AssertionError("selection did not attain the requested threshold")

    routed_ledger = next(row for row in ledgers if row.policy == "esft_routed_only")
    if (
        routed_ledger.checkpoint_units
        != len(selected_keys) * TOY_ROUTED_UNITS_PER_EXPERT
    ):
        raise AssertionError(
            "checkpoint payload does not match selected trainable experts"
        )

    return {
        "threshold": TOY_THRESHOLD,
        "selections": [asdict(selection) for selection in selections],
        "selected_expert_keys": selected_keys,
        "policy_ledgers": [
            {
                "policy": ledger.policy,
                "trainable_units": ledger.trainable_units,
                "checkpoint_units": ledger.checkpoint_units,
                "loaded_units": ledger.loaded_units,
                "note": ledger.note,
            }
            for ledger in ledgers
        ],
        "inference_contract": {
            "router_top_k": TOY_ROUTER_TOP_K,
            "routed_expert_applications_per_token": len(TOY_LAYER_SCORES)
            * TOY_ROUTER_TOP_K,
            "changed_by_customization_policy": False,
        },
    }


def main() -> None:
    """Print the fixed report as stable, reviewable JSON."""

    print(json.dumps(build_toy_report(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
