#!/usr/bin/env python3
"""Dependency-free exact-answer and proof-check record reference."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
from typing import Mapping


BOXED_INTEGER = re.compile(r"\\boxed\{([+-]?\d+)\}")
ANY_BOX = re.compile(r"\\boxed\{([^{}]*)\}")


def extract_one_boxed_integer(text: str) -> int:
    """Extract exactly one non-nested boxed integer or raise ValueError."""

    boxes = ANY_BOX.findall(text)
    if len(boxes) != 1:
        raise ValueError("response must contain exactly one non-nested box")
    match = BOXED_INTEGER.fullmatch(f"\\boxed{{{boxes[0].strip()}}}")
    if match is None:
        raise ValueError("boxed payload must be an integer")
    return int(match.group(1))


def score_exact_answer(text: str, expected: int) -> str:
    """Classify the final-answer object independently of its reasoning trace."""

    try:
        observed = extract_one_boxed_integer(text)
    except ValueError:
        return "error"
    return "accepted" if observed == expected else "incorrect"


def _string_list(record: Mapping[str, object], field: str) -> list[str]:
    value = record.get(field)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{field} must be a string list")
    return value


def classify_proof_record(record: Mapping[str, object]) -> str:
    """Classify typed checker feedback for one candidate proof."""

    errors = _string_list(record, "errors")
    sorries = _string_list(record, "sorries")
    timed_out = record.get("timed_out")
    complete = record.get("complete")
    return_code = record.get("return_code")
    if not isinstance(timed_out, bool) or not isinstance(complete, bool):
        raise ValueError("timed_out and complete must be booleans")
    if return_code is not None and not isinstance(return_code, int):
        raise ValueError("return_code must be an integer or null")
    if timed_out:
        return "timeout"
    if return_code != 0 or errors:
        return "failed"
    if not complete or sorries:
        return "incomplete"
    return "accepted"


def verify_lean_file(path: Path, *, executable: str = "lean") -> dict[str, object]:
    """Optionally run a local Lean executable without a shell."""

    resolved = shutil.which(executable)
    if resolved is None:
        return {"status": "unavailable", "executable": executable}
    try:
        completed = subprocess.run(
            [resolved, path.name],
            cwd=path.parent,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "executable": resolved}
    return {
        "status": "accepted" if completed.returncode == 0 else "failed",
        "executable": resolved,
        "return_code": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def build_report(case: Mapping[str, object]) -> dict[str, object]:
    """Evaluate the fixed informal and formal protocol records."""

    expected = case.get("expected_answer")
    responses = case.get("responses")
    proof_records = case.get("proof_records")
    if not isinstance(expected, int) or isinstance(expected, bool):
        raise ValueError("expected_answer must be an integer")
    if not isinstance(responses, list) or not isinstance(proof_records, list):
        raise ValueError("responses and proof_records must be lists")

    answer_rows: list[dict[str, object]] = []
    for row in responses:
        if not isinstance(row, dict) or not isinstance(row.get("text"), str):
            raise ValueError("each response must contain text")
        answer_rows.append(
            {"text": row["text"], "status": score_exact_answer(row["text"], expected)}
        )

    proof_rows: list[dict[str, object]] = []
    for row in proof_records:
        if not isinstance(row, dict) or not isinstance(row.get("name"), str):
            raise ValueError("each proof record must contain a name")
        proof_rows.append({"name": row["name"], "status": classify_proof_record(row)})
    return {
        "expected_answer": expected,
        "answer_rows": answer_rows,
        "proof_rows": proof_rows,
        "interpretation_limit": "checker validity does not prove formalization fidelity",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value
