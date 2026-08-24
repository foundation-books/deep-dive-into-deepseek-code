#!/usr/bin/env python3
"""Dependency-light checks for the printed boxed-answer checkpoint."""

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

import strict_boxed_answer_checkpoint as checkpoint


def main() -> None:
    extract = checkpoint.extract_one_boxed_integer
    assert extract("no boxed answer") == ("invalid:no-box", None)
    assert extract(r"Final: \boxed{-7}") == ("ok", -7)
    assert extract(r"Final: \boxed{ 42 }") == ("ok", 42)
    print("[OK] boxed-answer checkpoint checks passed")


if __name__ == "__main__":
    main()
