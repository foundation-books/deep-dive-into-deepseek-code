#!/usr/bin/env python3
"""Expose the fixed V3 pretraining state-ledger invariants."""

from pathlib import Path
from typing import Any, cast

from training_state_ledger_reference import build_report, load_case


fixture = Path(__file__).parent / "fixtures" / "training_state_case.json"
report = cast(dict[str, Any], build_report(load_case(fixture)))
checkpoint_fields = tuple(report["checkpoint"]["fields"])
expected_fields = tuple("parameters optimizer scheduler rng data metadata".split())
assert report["route_assignments"] == 24
assert report["stored_parameters"] == 184
assert report["logical_peak_bytes"] == 3008
assert report["communication_peak_bytes"] == 480
assert checkpoint_fields == expected_fields
assert report["checkpoint"]["recoverable"] is True


if __name__ == "__main__":
    print("routes=24; stored parameters=184")
    print("logical peak=3008 B; communication peak=480 B")
    print("recoverable checkpoint fields:", checkpoint_fields)
