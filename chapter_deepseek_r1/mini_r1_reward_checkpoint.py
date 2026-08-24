#!/usr/bin/env python3
"""Exercise the Chapter 9 reward adapter on three authored responses."""

from mini_r1_reward import score_response

responses = {
    "accepted": ("Final answer: (5,12) and (12,5). Verification: 5+12=17 and 5*12=60."),
    "parse_failure": "No parseable ordered pair is present.",
    "false_verification": (
        "Final answer: (5,12) and (12,5). Verification: 15+12=17 and 15*12=60."
    ),
}
scores = {name: score_response(text) for name, text in responses.items()}

assert scores["accepted"]["reward"] == 1.15
assert scores["accepted"]["reasons"] == []
assert scores["parse_failure"]["reward"] == 0.0
assert "parse-failure" in scores["parse_failure"]["reasons"]
assert scores["false_verification"]["reward"] == 1.05
assert scores["false_verification"]["format_ok"] is False

if __name__ == "__main__":
    for name, score in scores.items():
        print(name, "reward=", score["reward"], "reasons=", score["reasons"])
