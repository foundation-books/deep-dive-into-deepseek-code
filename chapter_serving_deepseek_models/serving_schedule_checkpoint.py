#!/usr/bin/env python3
"""Print the fixed two-request logical schedule."""

from __future__ import annotations

import json
from pathlib import Path

from serving_schedule_reference import load_case, simulate


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "two_request_schedule.json"
    requests, chunk_size = load_case(fixture)
    print(json.dumps(simulate(requests, chunk_size), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
