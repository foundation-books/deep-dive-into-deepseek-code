#!/usr/bin/env python3
"""Runnable solution entry point for the GRPO advantage exercise."""

from __future__ import annotations

import json

from grpo_advantage_checkpoint import group_advantages


if __name__ == "__main__":
    mean, sigma, advantages = group_advantages([1.1, 0.1, 0.0, 1.0])
    print(
        json.dumps(
            {"mean": mean, "sigma": sigma, "advantages": advantages},
            indent=2,
            sort_keys=True,
        )
    )
