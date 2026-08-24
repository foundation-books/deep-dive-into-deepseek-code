#!/usr/bin/env python3
"""Runnable solution entry point for the V3 shape-ledger exercise."""

from __future__ import annotations

import json
from pathlib import Path

from v3_shape_ledger_reference import ledger_report, load_config


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "v3_shape_config.json"
    print(json.dumps(ledger_report(load_config(fixture)), indent=2, sort_keys=True))
