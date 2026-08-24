#!/usr/bin/env python3
"""Dependency-light checks for the inference-cost reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from inference_cost_reference import (
    CacheShape,
    build_report,
    cache_bytes,
    decode_score_terms,
    dense_kv_width,
    load_case,
    prefill_score_terms,
)
import kv_cache_ledger_checkpoint as cache_checkpoint


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "v3_cache_case.json"
    report = build_report(load_case(fixture))
    toy = report["toy"]
    assert toy["mha_prefill_bytes"] == 576
    assert toy["mha_after_decode_bytes"] == 832
    assert toy["mqa_prefill_bytes"] == 288
    assert toy["mqa_after_decode_bytes"] == 416
    assert toy["latent_prefill_bytes"] == 108
    assert toy["latent_after_decode_bytes"] == 156
    assert toy["square_prefill_score_terms"] == 360
    assert toy["causal_prefill_score_terms"] == 216
    assert toy["decode_score_terms"] == 192

    v3 = report["v3"]
    assert v3["materialized_width_per_layer"] == 40960
    assert v3["absorbed_width_per_layer"] == 576
    assert v3["absorbed_bytes_per_token_all_layers"] == 70272
    assert round(v3["compression_ratio"], 1) == 71.1
    assert cache_checkpoint.cache_ledger == {
        "MHA": (576, 832),
        "MQA": (288, 416),
        "latent": (108, 156),
    }

    assert cache_bytes(CacheShape(2, dense_kv_width(2, 4, 4), 2), [6, 3]) == 576
    assert prefill_score_terms([0], 2, 4, causal=True) == 0
    assert decode_score_terms([6, 3], 0, 2, 4) == 0
    for invalid in (
        lambda: CacheShape(0, 8, 2),
        lambda: dense_kv_width(0, 4, 4),
        lambda: cache_bytes(CacheShape(1, 1, 1), []),
        lambda: decode_score_terms([3], -1, 1, 1),
    ):
        try:
            invalid()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input was accepted")
    print("[OK] inference cost and cache accounting checks passed")


if __name__ == "__main__":
    main()
