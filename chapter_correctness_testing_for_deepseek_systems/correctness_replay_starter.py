"""Starter scaffold for the correctness replay exercise."""

from typing import Any


def exact_oracle(expected: Any, observed: Any) -> bool:
    """Apply the declared exact equality rule."""

    raise NotImplementedError("do not silently introduce a tolerance")


def numerical_oracle(
    expected: list[float], observed: list[float], atol: float, rtol: float
) -> bool:
    """Apply one declared absolute-plus-relative rule to every coordinate."""

    raise NotImplementedError("validate shape and finiteness before comparing")


def classify(metadata_passed: bool, numerical_passed: bool) -> str:
    """Return none, metadata, numerical, or both."""

    raise NotImplementedError("keep metadata and numerical failures separate")
