"""Starter scaffold for the FlashMLA split-KV reduction exercise."""

__all__ = ["combine_split_outputs", "stable_logsumexp"]


def stable_logsumexp(values: list[float]) -> float:
    """Return a stable log-sum-exp over split normalizers."""

    _ = values
    raise NotImplementedError("subtract the largest value before exponentiation")


def combine_split_outputs(
    normalized_outputs: list[list[float]], split_lse: list[float]
) -> list[float]:
    """Rescale normalized split outputs into one global result."""

    _ = normalized_outputs, split_lse
    raise NotImplementedError("derive every split weight from the global LSE")
