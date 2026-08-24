"""Starter scaffold for the inference-cost exercises."""


def dense_kv_width(kv_heads: int, key_dim: int, value_dim: int) -> int:
    """Return stored K/V scalars per token and layer."""

    raise NotImplementedError("implement H_KV * (d_k + d_v)")


def cache_bytes(
    layers: int, positions: int, width_per_layer: int, element_bytes: int
) -> int:
    """Return cache storage for the declared shape."""

    raise NotImplementedError("retain every multiplier and validate its unit")


def causal_prefill_positions(length: int) -> int:
    """Return the visible causal score positions for one request."""

    raise NotImplementedError("implement S * (S + 1) // 2")
