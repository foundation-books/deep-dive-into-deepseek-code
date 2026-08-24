#!/usr/bin/env python3
"""Runnable solution entry point for the serving-schedule exercise."""

from __future__ import annotations

import json
from pathlib import Path

from serving_schedule_reference import load_case, simulate


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "two_request_schedule.json"
    request_specs, size = load_case(fixture)
    print(json.dumps(simulate(request_specs, size), indent=2, sort_keys=True))
