"""Starter scaffold for the V3 shape-ledger exercise."""

from typing import Mapping


def resolve_alias(config: Mapping[str, int], first: str, second: str) -> int:
    """Return one value while rejecting absent or conflicting aliases."""

    raise NotImplementedError("validate presence, positivity, and alias equality")


def materialized_kv_width(
    query_heads: int, qk_nope_dim: int, qk_rope_dim: int, value_dim: int
) -> int:
    """Return the counterfactual per-head K/V storage width."""

    raise NotImplementedError("retain the query-head and per-head dimensions")


def absorbed_cache_width(kv_lora_rank: int, qk_rope_dim: int) -> int:
    """Return the V3 latent plus positional cache width."""

    raise NotImplementedError("add the latent and RoPE-sensitive widths")
