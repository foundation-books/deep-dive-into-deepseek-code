#!/usr/bin/env python3
"""Dependency-light checks for the printed GRPO checkpoint."""

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

import grpo_advantage_checkpoint as checkpoint
import toy_reward_and_grpo as toy


def main() -> None:
    mean, sigma, advantages = checkpoint.group_advantages([0.7, 0.7, 0.7])
    assert round(mean, 1) == 0.7
    assert sigma == 0.0
    assert advantages == [0.0, 0.0, 0.0]
    payload = toy.build_payload("self-test")
    assert payload["record_id"] == "CH11_R1_ZERO_TOY_REWARD_GRPO_2026_06_28"
    assert payload["toy_reward_stats"]["mean"] == 0.55
    print("[OK] GRPO advantage checkpoint checks passed")


if __name__ == "__main__":
    main()
