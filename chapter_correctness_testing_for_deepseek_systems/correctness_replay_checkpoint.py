#!/usr/bin/env python3
"""Print the fixed correctness replay result."""

from __future__ import annotations

import json
from pathlib import Path

from correctness_replay_reference import evaluate_replay, load_fixture


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "replay_case.json"
    replay_case, observed, metadata = load_fixture(fixture)
    result = evaluate_replay(replay_case, observed, metadata)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
