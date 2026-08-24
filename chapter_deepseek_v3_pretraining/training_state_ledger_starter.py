"""Starter scaffold for the V3 pretraining state-ledger exercises."""

__all__ = ["resident_peak_bytes", "route_count", "stored_parameter_count"]


def stored_parameter_count(
    dense: int, shared: int, router: int, routed_experts: list[int]
) -> int:
    """Return all stored trainable scalars, not one token's active subset."""

    raise NotImplementedError("sum dense, shared, router, and every routed expert")


def route_count(tokens: int, top_k: int) -> int:
    """Return the number of token-expert assignments before capacity policy."""

    raise NotImplementedError("implement tokens * top_k")


def resident_peak_bytes(rows: dict[str, int]) -> int:
    """Return the logical resident peak from non-overlapping ledger classes."""

    raise NotImplementedError("sum persistent rows and the peak communication row")
