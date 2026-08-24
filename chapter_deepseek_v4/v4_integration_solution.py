#!/usr/bin/env python3
"""Runnable solution entry point for the V4 integration exercise."""

from __future__ import annotations

import json
from pathlib import Path

from v4_integration_reference import build_report, load_case


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "v4_integration_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))
