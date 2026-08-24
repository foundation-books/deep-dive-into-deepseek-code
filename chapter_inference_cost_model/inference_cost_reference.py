#!/usr/bin/env python3
"""Dependency-free inference cost and cache accounting references."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class CacheShape:
    layers: int
    width_per_layer: int
    element_bytes: int

    def __post_init__(self) -> None:
        if min(self.layers, self.width_per_layer, self.element_bytes) <= 0:
            raise ValueError("cache dimensions and element_bytes must be positive")


def dense_kv_width(kv_heads: int, key_dim: int, value_dim: int) -> int:
    """Return stored K/V scalars per token and layer."""

    if min(kv_heads, key_dim, value_dim) <= 0:
        raise ValueError("KV head count and dimensions must be positive")
    return kv_heads * (key_dim + value_dim)


def latent_cache_width(latent_dim: int, positional_dim: int = 0) -> int:
    """Return stored latent plus positional scalars per token and layer."""

    if latent_dim <= 0 or positional_dim < 0:
        raise ValueError("latent_dim must be positive and positional_dim non-negative")
    return latent_dim + positional_dim


def total_positions(lengths: int | Sequence[int]) -> int:
    """Normalize one length or a request-length collection."""

    values = [lengths] if isinstance(lengths, int) else list(lengths)
    if not values or any(value < 0 for value in values):
        raise ValueError("stored position lengths must be nonempty and non-negative")
    return sum(values)


def cache_bytes(shape: CacheShape, lengths: int | Sequence[int]) -> int:
    """Compute L * positions * stored-width * element-bytes."""

    return (
        shape.layers
        * total_positions(lengths)
        * shape.width_per_layer
        * shape.element_bytes
    )


def prefill_score_terms(
    lengths: Sequence[int], query_heads: int, head_dim: int, *, causal: bool
) -> int:
    """Count scalar dot-product terms for square or causal-prefill domains."""

    if query_heads <= 0 or head_dim <= 0:
        raise ValueError("query_heads and head_dim must be positive")
    positions = total_positions(lengths)
    if positions == 0:
        return 0
    domains = [length * length for length in lengths]
    if causal:
        domains = [length * (length + 1) // 2 for length in lengths]
    return query_heads * head_dim * sum(domains)


def decode_score_terms(
    prompt_lengths: Sequence[int], decode_steps: int, query_heads: int, head_dim: int
) -> int:
    """Count new-query score terms when each request decodes every step."""

    if decode_steps < 0:
        raise ValueError("decode_steps must be non-negative")
    if query_heads <= 0 or head_dim <= 0:
        raise ValueError("query_heads and head_dim must be positive")
    total_positions(prompt_lengths)
    visible_positions = sum(
        prompt + step
        for step in range(1, decode_steps + 1)
        for prompt in prompt_lengths
    )
    return query_heads * head_dim * visible_positions


def build_report(case: dict[str, object]) -> dict[str, object]:
    """Build the stable report used by the checkpoint and tests."""

    toy = case["toy"]
    v3 = case["v3"]
    if not isinstance(toy, dict) or not isinstance(v3, dict):
        raise ValueError("case must contain toy and v3 objects")

    toy_lengths = [int(value) for value in toy["prompt_lengths"]]
    layers = int(toy["layers"])
    element_bytes = int(toy["element_bytes"])
    key_dim = int(toy["key_dim"])
    value_dim = int(toy["value_dim"])
    mha_width = dense_kv_width(int(toy["mha_kv_heads"]), key_dim, value_dim)
    mqa_width = dense_kv_width(int(toy["mqa_kv_heads"]), key_dim, value_dim)
    toy_latent_width = latent_cache_width(int(toy["latent_dim"]))
    decoded_lengths = [length + int(toy["decode_steps"]) for length in toy_lengths]

    v3_materialized = dense_kv_width(
        int(v3["query_heads"]), int(v3["key_dim"]), int(v3["value_dim"])
    )
    v3_absorbed = latent_cache_width(int(v3["kv_lora_rank"]), int(v3["rope_dim"]))
    return {
        "toy": {
            "mha_prefill_bytes": cache_bytes(
                CacheShape(layers, mha_width, element_bytes), toy_lengths
            ),
            "mha_after_decode_bytes": cache_bytes(
                CacheShape(layers, mha_width, element_bytes), decoded_lengths
            ),
            "mqa_prefill_bytes": cache_bytes(
                CacheShape(layers, mqa_width, element_bytes), toy_lengths
            ),
            "mqa_after_decode_bytes": cache_bytes(
                CacheShape(layers, mqa_width, element_bytes), decoded_lengths
            ),
            "latent_prefill_bytes": cache_bytes(
                CacheShape(layers, toy_latent_width, element_bytes), toy_lengths
            ),
            "latent_after_decode_bytes": cache_bytes(
                CacheShape(layers, toy_latent_width, element_bytes), decoded_lengths
            ),
            "square_prefill_score_terms": prefill_score_terms(
                toy_lengths,
                int(toy["query_heads"]),
                int(toy["head_dim"]),
                causal=False,
            ),
            "causal_prefill_score_terms": prefill_score_terms(
                toy_lengths,
                int(toy["query_heads"]),
                int(toy["head_dim"]),
                causal=True,
            ),
            "decode_score_terms": decode_score_terms(
                toy_lengths,
                int(toy["decode_steps"]),
                int(toy["query_heads"]),
                int(toy["head_dim"]),
            ),
        },
        "v3": {
            "materialized_width_per_layer": v3_materialized,
            "absorbed_width_per_layer": v3_absorbed,
            "compression_ratio": v3_materialized / v3_absorbed,
            "absorbed_bytes_per_token_all_layers": cache_bytes(
                CacheShape(
                    int(v3["layers"]),
                    v3_absorbed,
                    int(v3["element_bytes"]),
                ),
                1,
            ),
        },
        "scope": asdict(CacheShape(layers, mha_width, element_bytes)),
        "interpretation_limit": "shape and storage accounting, not latency",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "v3_cache_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))
