#!/usr/bin/env python3
"""Runnable solution entry point for the boolcfg patch exercise."""

from __future__ import annotations

import json
from pathlib import Path

from boolcfg_patch_reference import (
    evaluate_patch,
    load_case,
)


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "boolcfg_patch_case.json"
    print(json.dumps(evaluate_patch(load_case(fixture)), indent=2, sort_keys=True))
