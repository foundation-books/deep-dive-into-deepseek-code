#!/usr/bin/env python3
"""Dependency-light checks for the V3 shape ledger."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from v3_shape_ledger_reference import build_ledger, load_config
import v3_parameter_ledger_checkpoint as parameter_checkpoint


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "v3_shape_config.json"
    config = load_config(fixture)
    ledger = build_ledger(config)
    assert ledger.hidden_size == 7168
    assert ledger.layers == 61
    assert ledger.dense_layers == 3
    assert ledger.moe_layers == 58
    assert ledger.materialized_kv_width == 40960
    assert ledger.absorbed_cache_width == 576
    assert ledger.routed_expert_applications == 464
    assert ledger.main_layer_ids == tuple(range(61))
    assert ledger.mtp_layer_ids == (61,)
    assert parameter_checkpoint.stored == 671_026_419_200
    assert parameter_checkpoint.active == 37_552_297_472
    assert parameter_checkpoint.rank_local == 42_905_638_400

    conflicting = dict(config)
    conflicting["n_layers"] = 60
    try:
        build_ledger(conflicting)
    except ValueError as exc:
        assert "conflicting aliases" in str(exc)
    else:
        raise AssertionError("conflicting layer aliases were accepted")

    invalid = dict(config)
    invalid["n_activated_experts"] = 512
    invalid["num_experts_per_tok"] = 512
    try:
        build_ledger(invalid)
    except ValueError as exc:
        assert "cannot exceed" in str(exc)
    else:
        raise AssertionError("invalid active-expert count was accepted")
    print("[OK] V3 shape-ledger checks passed")


if __name__ == "__main__":
    main()
