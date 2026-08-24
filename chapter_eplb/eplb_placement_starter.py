"""Starter scaffold for the EPLB placement exercise."""


def allocate_replica_counts(loads: list[float], physical_slots: int) -> list[int]:
    """Allocate every extra slot to the hottest current load-per-copy."""

    raise NotImplementedError("start with one copy per expert and update each score")


def greedy_pack(weights: list[float], devices: int) -> list[list[int]]:
    """Pack descending weights into equal-capacity devices."""

    raise NotImplementedError("choose the least-loaded eligible device at each step")


def validate_inverse_map(phy2log: list[int], log2phy: list[list[int]]) -> None:
    """Reject missing, duplicate, or stale inverse entries."""

    raise NotImplementedError("every inverse slot must map back to its logical expert")
