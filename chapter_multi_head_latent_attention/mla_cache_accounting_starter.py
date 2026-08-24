#!/usr/bin/env python3
"""Starter formulas for the MLA cache-accounting lab."""

from __future__ import annotations

from dataclasses import dataclass


GIB = 1024**3
KIB = 1024


@dataclass(frozen=True)
class CacheShape:
    layers: int
    kv_heads: int
    key_dim: int
    value_dim: int
    latent_dim: int
    rope_dim: int
    bytes_per_element: int = 2


@dataclass(frozen=True)
class CacheComparison:
    standard_token_bytes: int
    mla_token_bytes: int
    bytes_saved_per_token: int
    compression_ratio: float
    standard_capacity_tokens: int
    mla_capacity_tokens: int
    capacity_gain: float | None


def todo(name: str) -> None:
    raise NotImplementedError(f"Fill the TODO implementation for {name}.")


def require_positive(name: str, value: int) -> None:
    if value <= 0:
        raise ValueError(f"{name} must be positive")


def require_nonnegative(name: str, value: int) -> None:
    if value < 0:
        raise ValueError(f"{name} must be nonnegative")


def standard_kv_token_bytes(
    *,
    layers: int,
    kv_heads: int,
    key_dim: int,
    value_dim: int,
    bytes_per_element: int,
) -> int:
    """Return per-token bytes for a standard KV cache shard."""
    todo("standard_kv_token_bytes")


def mla_token_bytes(
    *,
    layers: int,
    latent_dim: int,
    rope_dim: int,
    bytes_per_element: int,
) -> int:
    """Return per-token bytes for a simplified MLA latent cache."""
    todo("mla_token_bytes")


def token_capacity(memory_bytes: int, token_bytes: int) -> int:
    """Return how many whole cached tokens fit in the memory budget."""
    todo("token_capacity")


def compare_cache_shapes(shape: CacheShape, memory_bytes: int) -> CacheComparison:
    """Compare footprints; capacity gain is undefined if the baseline fits zero."""
    todo("compare_cache_shapes")


def batch_cache_bytes(token_counts: list[int], token_bytes: int) -> int:
    """Return total cache bytes for several request lengths."""
    todo("batch_cache_bytes")


def teaching_shape() -> CacheShape:
    """Return the fixed shape used by the chapter exercise."""
    return CacheShape(
        layers=48,
        kv_heads=16,
        key_dim=128,
        value_dim=128,
        latent_dim=512,
        rope_dim=64,
        bytes_per_element=2,
    )


def main() -> None:
    print(
        "Fill the TODOs, then compare this output with "
        "mla_cache_accounting_solution.py."
    )


if __name__ == "__main__":
    main()
