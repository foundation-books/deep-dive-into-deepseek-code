"""Starter scaffold for the Engram lookup-and-gate exercise."""

__all__ = ["build_lookup_record", "find_collisions"]


def build_lookup_record(case: dict[str, object]) -> dict[str, object]:
    """Build deterministic addresses before applying the contextual gate."""

    _ = case
    raise NotImplementedError("separate token-derived addresses from gated use")


def find_collisions(records: list[dict[str, object]]) -> list[dict[str, object]]:
    """Report equal table/head addresses without equating their contexts."""

    _ = records
    raise NotImplementedError("group collisions by hash head and table")
