#!/usr/bin/env python3
"""Dependency-light checks for the DeepSeek-R1 mini-lab artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import mini_r1_reward as reward


def main() -> None:
    root = Path(__file__).parent
    reward.self_test()

    prompt_lines = (
        (root / "mini_r1_prompts.jsonl").read_text(encoding="utf-8").splitlines()
    )
    assert len(prompt_lines) == 1
    prompt = json.loads(prompt_lines[0])
    assert prompt["reward_model"]["ground_truth"]["ordered_pairs"] == [
        [5, 12],
        [12, 5],
    ]

    contract = json.loads(
        (root / "mini_r1_verl_record.example.json").read_text(encoding="utf-8")
    )
    serialized = json.dumps(contract, sort_keys=True)
    assert "experiments/" not in serialized
    assert contract["data"]["train_path"] == (
        "chapter_deepseek_r1/mini_r1_prompts.jsonl"
    )
    assert contract["reward"]["module"] == ("chapter_deepseek_r1/mini_r1_reward.py")
    print("[OK] DeepSeek-R1 mini-lab companion checks passed")


if __name__ == "__main__":
    main()
