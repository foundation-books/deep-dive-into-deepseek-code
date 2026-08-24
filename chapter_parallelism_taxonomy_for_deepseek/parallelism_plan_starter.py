"""Starter scaffold for the parallelism ownership-plan exercise."""

__all__ = ["rank_coordinates", "collective_volume"]


def rank_coordinates(world_size: int, axes: dict[str, int]) -> list[dict[str, int]]:
    """Map ranks over independent axes without multiplying overlapping groups."""

    _ = world_size, axes
    raise NotImplementedError("validate the independent coordinate product")


def collective_volume(spec: dict[str, object]) -> dict[str, int]:
    """Report algorithm-independent input and output buffer volumes."""

    _ = spec
    raise NotImplementedError("keep buffer accounting separate from wire traffic")
