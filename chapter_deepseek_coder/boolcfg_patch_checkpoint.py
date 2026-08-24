#!/usr/bin/env python3
"""Expose the authored BoolCFG patch-scope evaluation."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from boolcfg_patch_reference import (
    evaluate_patch,
    load_case,
)


fixture = Path(__file__).parent / "fixtures" / "boolcfg_patch_case.json"
report = cast(dict[str, Any], evaluate_patch(load_case(fixture)))
behavior_passes = tuple(row["passed"] for row in report["behavior"])

assert report["status"] == "accepted"
assert report["files_changed"] == ["boolcfg/parser.py"]
assert behavior_passes == (True, True, True, True, True)


if __name__ == "__main__":
    print(f"status={report['status']}; files={report['files_changed']}")
    print(f"authored behavior cases={len(behavior_passes)}; all passed")
