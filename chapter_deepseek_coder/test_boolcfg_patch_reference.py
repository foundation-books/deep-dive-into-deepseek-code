#!/usr/bin/env python3
"""Dependency-light checks for the fixture-only boolcfg patch lab."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from boolcfg_patch_reference import evaluate_patch, load_case


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "boolcfg_patch_case.json"
    case = load_case(fixture)
    report = evaluate_patch(case)
    assert report["status"] == "accepted"
    assert len(report["behavior"]) == 5
    assert all(row["passed"] for row in report["behavior"])

    wrong_path = deepcopy(case)
    wrong_path["patch"]["path"] = "boolcfg/tests.py"
    assert evaluate_patch(wrong_path)["status"] == "forbidden-path"

    stale = deepcopy(case)
    stale["patch"]["old"] = "stale context"
    assert evaluate_patch(stale)["status"] == "unapplied"

    unsafe = deepcopy(case)
    unsafe["patch"]["new"] = "import os\ndef parse_bool(text):\n    return True\n"
    assert evaluate_patch(unsafe)["status"] == "unsafe-source"

    behavior_failure = deepcopy(case)
    behavior_failure["patch"]["new"] = (
        "def parse_bool(text):\n"
        "    normalized = text.strip()\n"
        '    if normalized == "true":\n'
        "        return True\n"
        '    if normalized == "false":\n'
        "        return False\n"
        "    raise BoolValueError(text)\n"
    )
    assert evaluate_patch(behavior_failure)["status"] == "failed-tests"
    print("[OK] safe boolcfg patch checks passed")


if __name__ == "__main__":
    main()
