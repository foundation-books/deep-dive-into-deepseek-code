"""Starter scaffold for the DeepSeek-V3.2 sparse-selection exercise."""

__all__ = ["select_sparse_positions"]


def select_sparse_positions(
    scores: list[float], query_position: int, top_k: int, local_window: int
) -> dict[str, object]:
    """Select causal top-k and local positions, then deduplicate their union."""

    _ = scores, query_position, top_k, local_window
    raise NotImplementedError("preserve causality, tie order, and branch identity")
