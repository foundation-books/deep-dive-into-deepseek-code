#!/usr/bin/env python3
"""Print the fixed TileKernels-style MoE route-map report."""

from __future__ import annotations

import json
from pathlib import Path

from moe_route_map_reference import (
    build_report,
    load_case,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "moe_route_map_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
