#!/usr/bin/env python3
"""Runnable solution entry point for the long-context record exercise."""

from __future__ import annotations

import json
from pathlib import Path

from long_context_record_reference import (
    build_report,
    load_case,
)


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "long_context_record_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))
