# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/harness_manifest_core.py
"""Shared execution engine for private and public harness manifests.

The two manifests intentionally declare different inventories.  Selection,
phase dispatch, command-line parsing, and result reporting belong here so their
behavior cannot drift independently.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import sys


FailureList = list[str]
Validator = Callable[[], FailureList]
ValidatorMap = Mapping[str, Validator]
ManifestValidator = Callable[[str, list[str]], FailureList]


@dataclass(frozen=True)
class Harness:
    label: str
    required_files: tuple[str, ...]
    public: bool = False
    self_test_exemption: str | None = None
    evidence_exemption: str | None = None


def select_harnesses(
    harnesses: tuple[Harness, ...],
    labels: Sequence[str],
    *,
    public_only: bool = False,
) -> tuple[Harness, ...]:
    """Select declared harnesses, enforcing public-release availability."""

    by_label = {harness.label: harness for harness in harnesses}
    if not labels:
        if public_only:
            return tuple(harness for harness in harnesses if harness.public)
        return harnesses

    selected = tuple(by_label[label] for label in labels)
    unavailable = [harness.label for harness in selected if not harness.public]
    if public_only and unavailable:
        raise ValueError(
            "not included in public companion release: "
            + ", ".join(sorted(unavailable))
        )
    return selected


def run_phase_validators(
    selected: tuple[Harness, ...],
    *,
    shared_ok: bool,
    harness_structure_ok: Mapping[str, bool],
    command: str,
    self_test_validators: ValidatorMap,
    evidence_validators: ValidatorMap,
) -> FailureList:
    """Run validators only for structurally valid selected harnesses."""

    normalized_command = "structure" if command == "check" else command
    groups: list[tuple[str, ValidatorMap]] = []
    if normalized_command in {"self-test", "full"}:
        groups.append(("self-test", self_test_validators))
    if normalized_command in {"evidence-regression", "full"}:
        groups.append(("evidence-regression", evidence_validators))

    failures: FailureList = []
    for phase, validators in groups:
        for harness in selected:
            if not shared_ok or not harness_structure_ok[harness.label]:
                continue
            validator = validators.get(harness.label)
            if validator is None:
                continue
            try:
                failures.extend(validator())
            except Exception as exc:
                failures.append(
                    f"{harness.label}: {phase} validator failed: "
                    f"{type(exc).__name__}: {exc}"
                )
    return failures


def build_parser(harnesses: Sequence[Harness]) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate maintained experiment harness records."
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=("check", "structure", "self-test", "evidence-regression", "full"),
        default="check",
        help=(
            "check/structure validate inventory only; self-test runs local "
            "harness self-tests; evidence-regression also checks frozen result records"
        ),
    )
    parser.add_argument(
        "--only",
        action="append",
        choices=tuple(harness.label for harness in harnesses),
        default=[],
        help="validate only the named harness; may be repeated",
    )
    return parser


def run_manifest_cli(
    harnesses: Sequence[Harness],
    validate_manifest: ManifestValidator,
    argv: list[str] | None = None,
) -> int:
    """Parse one manifest command and render its stable CLI result."""

    args = build_parser(harnesses).parse_args(sys.argv[1:] if argv is None else argv)
    failures = validate_manifest(args.command, args.only)
    if failures:
        print("[FAIL] experiment harness manifest failed", file=sys.stderr)
        for failure in failures:
            print(f"  {failure}", file=sys.stderr)
        return 1

    scope = f" for {', '.join(args.only)}" if args.only else ""
    print(f"[OK] experiment harness {args.command} passed{scope}")
    return 0
