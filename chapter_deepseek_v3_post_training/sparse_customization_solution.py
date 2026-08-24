#!/usr/bin/env python3
"""Runnable solution entry point for the sparse-customization exercise."""

from __future__ import annotations

import json

from sparse_customization_checkpoint import (
    build_toy_report,
)


if __name__ == "__main__":
    print(json.dumps(build_toy_report(), indent=2, sort_keys=True))
