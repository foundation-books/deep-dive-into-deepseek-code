"""Starter scaffold for the block-scaled GEMM exercise."""


def reconstruct_row(
    payload: list[float], scales: list[float], block_width: int
) -> list[float]:
    """Apply one scale to each declared K block."""

    raise NotImplementedError("validate scale count before reconstructing values")


def dot(left: list[float], right: list[float]) -> float:
    """Compute one high-precision reference dot product."""

    raise NotImplementedError("validate the shared reduction width")


def within_tolerance(expected: float, actual: float, atol: float, rtol: float) -> bool:
    """Apply the declared absolute-plus-relative rule."""

    raise NotImplementedError(
        "compare abs(actual - expected) with atol + rtol*abs(expected)"
    )
