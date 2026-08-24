#!/usr/bin/env python3
"""Validated DeepSeek-V3 configuration and shape-ledger reference."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Mapping


ALIASES: dict[str, tuple[str, ...]] = {
    "hidden_size": ("hidden_size", "dim"),
    "layers": ("num_hidden_layers", "n_layers"),
    "dense_layers": ("first_k_dense_replace", "n_dense_layers"),
    "query_heads": ("num_attention_heads", "n_heads"),
    "kv_lora_rank": ("kv_lora_rank",),
    "qk_nope_dim": ("qk_nope_head_dim",),
    "qk_rope_dim": ("qk_rope_head_dim",),
    "value_dim": ("v_head_dim",),
    "routed_experts": ("n_routed_experts",),
    "shared_experts": ("n_shared_experts",),
    "active_experts": ("num_experts_per_tok", "n_activated_experts"),
    "mtp_modules": ("num_nextn_predict_layers",),
}


def resolve_positive_int(config: Mapping[str, object], logical_name: str) -> int:
    """Resolve one logical field and reject conflicting aliases."""

    names = ALIASES[logical_name]
    present = [(name, config[name]) for name in names if name in config]
    if not present:
        raise ValueError(f"missing configuration field for {logical_name}")
    values: list[int] = []
    for name, raw in present:
        if isinstance(raw, bool) or not isinstance(raw, int) or raw <= 0:
            raise ValueError(f"{name} must be a positive integer")
        values.append(raw)
    if len(set(values)) != 1:
        rendered = ", ".join(f"{name}={value}" for name, value in present)
        raise ValueError(f"conflicting aliases for {logical_name}: {rendered}")
    return values[0]


@dataclass(frozen=True)
class V3ShapeLedger:
    hidden_size: int
    layers: int
    dense_layers: int
    moe_layers: int
    query_heads: int
    key_width_per_head: int
    value_width_per_head: int
    materialized_kv_width: int
    absorbed_cache_width: int
    routed_experts: int
    shared_experts: int
    active_experts: int
    routed_expert_applications: int
    mtp_modules: int
    main_layer_ids: tuple[int, ...]
    mtp_layer_ids: tuple[int, ...]


def build_ledger(config: Mapping[str, object]) -> V3ShapeLedger:
    """Validate the chapter fields and derive their architecture roles."""

    values = {name: resolve_positive_int(config, name) for name in ALIASES}
    if values["dense_layers"] > values["layers"]:
        raise ValueError("dense layer prefix cannot exceed the main layer count")
    if values["active_experts"] > values["routed_experts"]:
        raise ValueError("active experts cannot exceed the routed expert pool")
    key_width = values["qk_nope_dim"] + values["qk_rope_dim"]
    moe_layers = values["layers"] - values["dense_layers"]
    main_ids = tuple(range(values["layers"]))
    mtp_ids = tuple(range(values["layers"], values["layers"] + values["mtp_modules"]))
    return V3ShapeLedger(
        hidden_size=values["hidden_size"],
        layers=values["layers"],
        dense_layers=values["dense_layers"],
        moe_layers=moe_layers,
        query_heads=values["query_heads"],
        key_width_per_head=key_width,
        value_width_per_head=values["value_dim"],
        materialized_kv_width=values["query_heads"] * (key_width + values["value_dim"]),
        absorbed_cache_width=values["kv_lora_rank"] + values["qk_rope_dim"],
        routed_experts=values["routed_experts"],
        shared_experts=values["shared_experts"],
        active_experts=values["active_experts"],
        routed_expert_applications=moe_layers * values["active_experts"],
        mtp_modules=values["mtp_modules"],
        main_layer_ids=main_ids,
        mtp_layer_ids=mtp_ids,
    )


def ledger_report(config: Mapping[str, object]) -> dict[str, object]:
    ledger = build_ledger(config)
    report = {
        "hidden_size": ledger.hidden_size,
        "layers": ledger.layers,
        "dense_layers": ledger.dense_layers,
        "moe_layers": ledger.moe_layers,
        "query_heads": ledger.query_heads,
        "key_width_per_head": ledger.key_width_per_head,
        "value_width_per_head": ledger.value_width_per_head,
        "materialized_kv_width": ledger.materialized_kv_width,
        "absorbed_cache_width": ledger.absorbed_cache_width,
        "routed_experts": ledger.routed_experts,
        "shared_experts": ledger.shared_experts,
        "active_experts": ledger.active_experts,
        "routed_expert_applications": ledger.routed_expert_applications,
        "mtp_modules": ledger.mtp_modules,
        "main_layer_ids": ledger.main_layer_ids,
        "mtp_layer_ids": ledger.mtp_layer_ids,
    }
    report["cache_compression_ratio"] = (
        ledger.materialized_kv_width / ledger.absorbed_cache_width
    )
    report["scope"] = "shape ledger; no weight loading or inference"
    return report


def load_config(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("configuration fixture must contain an object")
    return value


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "v3_shape_config.json"
    print(json.dumps(ledger_report(load_config(fixture)), indent=2, sort_keys=True))
