"""Starter scaffold for canonical multimodal-record calculations."""

__all__ = ["normalize_box", "patch_positions", "score_exact_count"]


def patch_positions(width: int, height: int, patch_size: int) -> int:
    """Return the rectangular patch-grid position count."""

    raise NotImplementedError("validate divisibility before multiplying grid sides")


def normalize_box(
    box: tuple[int, int, int, int], width: int, height: int
) -> tuple[float, float, float, float]:
    """Map one source-image pixel box into normalized coordinates."""

    raise NotImplementedError("preserve the source-image frame")


def score_exact_count(text: str, accepted_counts: set[int]) -> str:
    """Return accepted, incorrect, or invalid for one count response."""

    raise NotImplementedError("normalize number words separately from task type")
