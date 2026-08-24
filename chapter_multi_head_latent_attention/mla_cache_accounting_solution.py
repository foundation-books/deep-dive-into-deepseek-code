#!/usr/bin/env python3
"""Reference formulas for the MLA cache-accounting lab."""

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
    for name, value in (
        ("layers", layers),
        ("kv_heads", kv_heads),
        ("key_dim", key_dim),
        ("value_dim", value_dim),
        ("bytes_per_element", bytes_per_element),
    ):
        require_positive(name, value)
    return layers * kv_heads * (key_dim + value_dim) * bytes_per_element


def mla_token_bytes(
    *,
    layers: int,
    latent_dim: int,
    rope_dim: int,
    bytes_per_element: int,
) -> int:
    """Return per-token bytes for a simplified MLA latent cache."""
    for name, value in (
        ("layers", layers),
        ("latent_dim", latent_dim),
        ("rope_dim", rope_dim),
        ("bytes_per_element", bytes_per_element),
    ):
        require_positive(name, value)
    return layers * (latent_dim + rope_dim) * bytes_per_element


def token_capacity(memory_bytes: int, token_bytes: int) -> int:
    """Return how many whole cached tokens fit in the memory budget."""
    require_nonnegative("memory_bytes", memory_bytes)
    require_positive("token_bytes", token_bytes)
    return memory_bytes // token_bytes


def compare_cache_shapes(shape: CacheShape, memory_bytes: int) -> CacheComparison:
    """Compare footprints; capacity gain is undefined if the baseline fits zero."""
    standard = standard_kv_token_bytes(
        layers=shape.layers,
        kv_heads=shape.kv_heads,
        key_dim=shape.key_dim,
        value_dim=shape.value_dim,
        bytes_per_element=shape.bytes_per_element,
    )
    mla = mla_token_bytes(
        layers=shape.layers,
        latent_dim=shape.latent_dim,
        rope_dim=shape.rope_dim,
        bytes_per_element=shape.bytes_per_element,
    )
    standard_capacity = token_capacity(memory_bytes, standard)
    mla_capacity = token_capacity(memory_bytes, mla)
    return CacheComparison(
        standard_token_bytes=standard,
        mla_token_bytes=mla,
        bytes_saved_per_token=standard - mla,
        compression_ratio=round(standard / mla, 6),
        standard_capacity_tokens=standard_capacity,
        mla_capacity_tokens=mla_capacity,
        capacity_gain=(
            round(mla_capacity / standard_capacity, 6) if standard_capacity else None
        ),
    )


def batch_cache_bytes(token_counts: list[int], token_bytes: int) -> int:
    """Return total cache bytes for several request lengths."""
    require_positive("token_bytes", token_bytes)
    total_tokens = 0
    for index, token_count in enumerate(token_counts):
        require_nonnegative(f"token_counts[{index}]", token_count)
        total_tokens += token_count
    return total_tokens * token_bytes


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
    shape = teaching_shape()
    comparison = compare_cache_shapes(shape, memory_bytes=24 * GIB)
    print(f"standard_token_kib={comparison.standard_token_bytes // KIB}")
    print(f"mla_token_kib={comparison.mla_token_bytes // KIB}")
    print(f"compression_ratio={comparison.compression_ratio}")
    print(f"capacity_gain={comparison.capacity_gain}")


if __name__ == "__main__":
    main()
