#!/usr/bin/env python3
"""Runnable solution entry point for the correctness replay exercise."""

from __future__ import annotations

import json
from pathlib import Path

from correctness_replay_reference import evaluate_replay, load_fixture


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "replay_case.json"
    replay_case, output, metadata = load_fixture(fixture)
    result = evaluate_replay(replay_case, output, metadata)
    print(json.dumps(result, indent=2, sort_keys=True))
