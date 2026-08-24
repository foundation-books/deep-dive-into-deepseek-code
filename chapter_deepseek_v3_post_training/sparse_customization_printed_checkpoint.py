#!/usr/bin/env python3
"""Expose the fixed sparse-customization ledger printed in Chapter 7."""

from typing import Any, cast

from sparse_customization_checkpoint import build_toy_report

report = cast(dict[str, Any], build_toy_report())
ledgers = {row["policy"]: row for row in report["policy_ledgers"]}
selected_experts = len(report["selected_expert_keys"])
checkpoint_units = {
    policy: ledgers[policy]["checkpoint_units"]
    for policy in ("full_sft", "lora", "qlora", "esft_routed_only")
}
applications = report["inference_contract"]["routed_expert_applications_per_token"]

assert selected_experts == 7
assert checkpoint_units == {
    "full_sft": 73,
    "lora": 8,
    "qlora": 8,
    "esft_routed_only": 14,
}
assert applications == 6

if __name__ == "__main__":
    print(f"selected routed experts={selected_experts}")
    print(f"checkpoint parameter units={checkpoint_units}")
    print(f"routed expert applications/token={applications}")
