#!/usr/bin/env python3
"""Runnable solution entry point for strict boxed-answer extraction."""

from __future__ import annotations

import json

from strict_boxed_answer_checkpoint import (
    extract_one_boxed_integer,
)


if __name__ == "__main__":
    examples = [r"Final: \boxed{32}", r"Final: \boxed{1+2}", "No final box"]
    print(
        json.dumps(
            [
                {"text": example, "result": extract_one_boxed_integer(example)}
                for example in examples
            ],
            indent=2,
        )
    )
