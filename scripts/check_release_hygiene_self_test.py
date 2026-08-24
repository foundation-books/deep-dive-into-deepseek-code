#!/usr/bin/env python3
"""Self-test the companion release hygiene checker contracts."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile

import check_release_hygiene as hygiene


def messages(violations: list[hygiene.Violation]) -> list[str]:
    return [violation.message for violation in violations]


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def expect_message(violations: list[hygiene.Violation], fragment: str) -> None:
    found = any(fragment in message for message in messages(violations))
    expect(
        found,
        f"expected violation containing {fragment!r}, got {messages(violations)!r}",
    )


def check_forbidden_file_contract() -> None:
    violations = hygiene.audit_forbidden_public_files(
        [
            Path(".env"),
            Path(".env.local"),
            Path(".env.example"),
            Path("notes.txt"),
        ]
    )
    violation_paths = {violation.path.name for violation in violations}
    expect(".env" in violation_paths, "plain .env must be forbidden")
    expect(".env.local" in violation_paths, "local env variants must be forbidden")
    expect(".env.example" not in violation_paths, ".env.example must be publishable")
    expect("notes.txt" not in violation_paths, "ordinary text file must be allowed")


def check_secret_and_path_contract() -> None:
    secret_name = "OPENAI_" + "API_KEY"
    secret_value = "sk-" + ("a" * 24)
    secret_violations = hygiene.audit_text(
        Path("sample.md"), f"{secret_name}={secret_value}"
    )
    expect_message(secret_violations, "appears to assign a secret")

    placeholder = "<redacted>"
    placeholder_violations = hygiene.audit_text(
        Path("sample.md"), f"{secret_name}={placeholder}"
    )
    expect(not placeholder_violations, "redacted secret placeholder should be allowed")

    env_read_violations = hygiene.audit_text(
        Path("sample.py"), f'{secret_name} = os.environ["{secret_name}"]'
    )
    expect(not env_read_violations, "environment secret reads should be allowed")

    local_path = "/" + "Users/" + "alice/project/output.json"
    path_violations = hygiene.audit_text(Path("sample.md"), local_path)
    expect_message(path_violations, "leaks a local absolute path")


def check_text_file_shape_contract() -> None:
    clean = hygiene.audit_text_file_shape(Path("sample.py"), "print('ok')\n")
    expect(not clean, "single final newline should be accepted")

    violations = hygiene.audit_text_file_shape(Path("sample.py"), "print('ok')\n\n")
    expect_message(violations, "blank line at EOF")


def check_notebook_contract() -> None:
    secret_name = "OPENAI_" + "API_KEY"
    secret_value = "sk-" + ("b" * 24)
    local_path = "/" + "Users/" + "alice/" + "private/notebook.json"
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "execution_count": 7,
                "metadata": {},
                "outputs": [
                    {"output_type": "stream", "name": "stdout", "text": ["hi\n"]}
                ],
                "source": ["!python demo.py\n"],
            }
        ],
        "metadata": {"artifact": local_path, secret_name: secret_value},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "demo.ipynb"
        path.write_text(json.dumps(notebook), encoding="utf-8")
        violations = hygiene.audit_notebook(path)

    expect_message(violations, "has outputs")
    expect_message(violations, "has execution_count")
    expect_message(violations, "uses shell-out")
    expect_message(violations, "leaks a local absolute path")
    expect_message(violations, "contains a secret-like literal")


def check_chapter_homework_triplet_contract() -> None:
    chapter_dir = hygiene.CODE_ROOT / "chapter_demo"
    good_files = [
        chapter_dir / "README.md",
        chapter_dir / "demo_starter.py",
        chapter_dir / "demo_solution.py",
        chapter_dir / "test_demo.py",
    ]
    expect(
        not hygiene.audit_chapter_homework_triplets(good_files),
        "complete chapter homework triplet should be accepted",
    )

    missing_solution = [
        chapter_dir / "README.md",
        chapter_dir / "demo_starter.py",
        chapter_dir / "test_demo.py",
    ]
    violations = hygiene.audit_chapter_homework_triplets(missing_solution)
    expect_message(violations, "missing paired solution")

    missing_readme_and_test = [
        chapter_dir / "demo_starter.py",
        chapter_dir / "demo_solution.py",
    ]
    violations = hygiene.audit_chapter_homework_triplets(missing_readme_and_test)
    expect_message(violations, "needs README.md")
    expect_message(violations, "needs at least one test_*.py")


def main() -> int:
    check_forbidden_file_contract()
    check_secret_and_path_contract()
    check_text_file_shape_contract()
    check_notebook_contract()
    check_chapter_homework_triplet_contract()
    print("[OK] release hygiene self-test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
