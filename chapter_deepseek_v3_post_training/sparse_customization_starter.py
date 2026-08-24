"""Starter scaffold for the V3 sparse-customization exercise."""

__all__ = ["customization_ledger", "select_experts"]


def select_experts(scores: list[float], threshold: float) -> tuple[int, ...]:
    """Select experts until normalized cumulative mass reaches the threshold."""

    _ = scores, threshold
    raise NotImplementedError("rank by score with a stable expert-id tie break")


def customization_ledger(
    selected_experts: int, routed_units_per_expert: int, base_units: int
) -> dict[str, int]:
    """Separate trainable/checkpoint units from the full loaded base."""

    _ = selected_experts, routed_units_per_expert, base_units
    raise NotImplementedError("selected routed experts do not shrink loaded state")
