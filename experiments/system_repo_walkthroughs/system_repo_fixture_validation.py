# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/system_repo_walkthroughs/system_repo_fixture_validation.py
"""Complete tracked-output validation for system repository walkthrough fixtures."""

from __future__ import annotations

from collections.abc import Callable
import json
from pathlib import Path
import shlex
from typing import Any


CANONICAL_BUILD_COMMAND = (
    "python3 -B -m experiments.system_repo_walkthroughs."
    "system_repo_walkthroughs build --output-dir "
    "experiments/system_repo_walkthroughs"
)

CONTRACT_CHAPTER_DIRS = {
    "serving_stack": "chapter_serving_deepseek_models",
    "flashmla": "chapter_flashmla",
    "deepgemm": "chapter_deepgemm",
    "deepep": "chapter_deepep",
    "eplb": "chapter_eplb",
    "dualpipe": "chapter_dualpipe",
    "threefs": "chapter_3fs",
}

SURFACE_CHAPTER_DIRS = {
    "SGLang": "chapter_serving_deepseek_models",
    "FlashMLA": "chapter_flashmla",
    "DeepGEMM": "chapter_deepgemm",
    "DeepEP": "chapter_deepep",
    "EPLB": "chapter_eplb",
    "DualPipe": "chapter_dualpipe",
    "3FS": "chapter_3fs",
}


def normalize_build_command(command: str, *, fixture_dir: Path) -> str:
    """Canonicalize equivalent local invocations stored in tracked fixtures."""

    argv = shlex.split(command)
    if not argv:
        raise ValueError("fixture build command is empty")
    if Path(argv[0]).name.startswith("python"):
        argv[0] = "python3"
    script_suffix = "experiments/system_repo_walkthroughs/system_repo_walkthroughs.py"
    for index, token in enumerate(argv):
        if token.replace("\\", "/").endswith(script_suffix):
            argv[index : index + 1] = [
                "-m",
                "experiments.system_repo_walkthroughs.system_repo_walkthroughs",
            ]
        if index and argv[index - 1] == "--output-dir":
            candidate = Path(token).expanduser()
            candidate_matches_fixture = candidate.is_absolute() and candidate.resolve(
                strict=False
            ) == fixture_dir.resolve(strict=False)
            if candidate_matches_fixture or token.replace("\\", "/").endswith(
                "experiments/system_repo_walkthroughs"
            ):
                argv[index] = "experiments/system_repo_walkthroughs"
    return shlex.join(argv)


def normalized_contract_payload(
    payload: dict[str, Any], *, fixture_dir: Path
) -> dict[str, Any]:
    normalized = json.loads(json.dumps(payload))
    command = normalized.get("command")
    if not isinstance(command, str):
        raise ValueError("contract fixture command must be a string")
    normalized["command"] = normalize_build_command(command, fixture_dir=fixture_dir)
    return normalized


def read_json_object(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    return payload


def printed_chapter_map(fixture_dir: Path) -> dict[str, str]:
    """Load the authoritative current print map in source or release layouts."""

    companion_root = fixture_dir.resolve().parents[1]
    module_root = Path(__file__).resolve().parents[2]
    candidates = (
        companion_root / "chapter_coverage.json",
        companion_root / "code" / "chapter_coverage.json",
        module_root / "chapter_coverage.json",
        module_root / "code" / "chapter_coverage.json",
    )
    coverage_path = next((path for path in candidates if path.is_file()), None)
    if coverage_path is None:
        raise FileNotFoundError("could not locate chapter_coverage.json")
    rows = read_json_object(coverage_path).get("chapters")
    if not isinstance(rows, list):
        raise ValueError("chapter_coverage.json chapters must be a list")
    chapter_map: dict[str, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("chapter_coverage.json chapter rows must be objects")
        chapter = row.get("chapter")
        printed = row.get("printed")
        if not isinstance(chapter, str) or not isinstance(printed, str):
            raise ValueError("chapter coverage rows require string chapter and printed")
        chapter_map[chapter] = printed
    return chapter_map


def validate_printed_chapters(
    fixture_dir: Path,
    contracts_payload: dict[str, Any],
    source_manifest: dict[str, Any],
) -> None:
    """Reject generated metadata that disagrees with the current print map."""

    chapter_map = printed_chapter_map(fixture_dir)
    contracts = contracts_payload.get("contracts")
    if not isinstance(contracts, dict):
        raise ValueError("system contracts payload must contain a contracts object")
    mismatches: list[str] = []
    for contract, chapter_dir in CONTRACT_CHAPTER_DIRS.items():
        row = contracts.get(contract)
        if not isinstance(row, dict):
            raise ValueError(f"system contracts payload is missing {contract}")
        expected = chapter_map[chapter_dir]
        if row.get("chapter") != expected:
            mismatches.append(
                f"{contract} records printed chapter {row.get('chapter')!r}; "
                f"chapter_coverage.json requires {expected!r}"
            )

    surfaces = source_manifest.get("surfaces")
    if not isinstance(surfaces, list):
        raise ValueError("source manifest must contain a surfaces list")
    surfaces_by_name = {
        row.get("name"): row for row in surfaces if isinstance(row, dict)
    }
    for surface, chapter_dir in SURFACE_CHAPTER_DIRS.items():
        row = surfaces_by_name.get(surface)
        if not isinstance(row, dict):
            raise ValueError(f"source manifest is missing {surface}")
        expected = chapter_map[chapter_dir]
        printed_sections = row.get("printed_sections")
        if not isinstance(printed_sections, str) or not printed_sections.startswith(
            f"{expected}."
        ):
            mismatches.append(
                f"{surface} records printed sections {printed_sections!r}; "
                f"chapter_coverage.json requires chapter {expected!r}"
            )
    if mismatches:
        raise AssertionError(
            "printed chapter metadata disagrees with chapter_coverage.json:\n- "
            + "\n- ".join(mismatches)
        )


def validate_tracked_outputs(
    fixture_dir: Path,
    build_contracts: Callable[[str], dict[str, Any]],
    build_source_manifest: Callable[[], dict[str, Any]],
) -> None:
    expected_contracts = normalized_contract_payload(
        build_contracts(CANONICAL_BUILD_COMMAND), fixture_dir=fixture_dir
    )
    actual_contracts = normalized_contract_payload(
        read_json_object(fixture_dir / "system_repo_contracts.example.json"),
        fixture_dir=fixture_dir,
    )
    if actual_contracts != expected_contracts:
        raise AssertionError(
            "system_repo_contracts.example.json drifted from complete generated "
            "output; rerun the documented build command"
        )

    expected_manifest = json.loads(json.dumps(build_source_manifest()))
    actual_manifest = read_json_object(
        fixture_dir / "source_surface_manifest.example.json"
    )
    if actual_manifest != expected_manifest:
        raise AssertionError(
            "source_surface_manifest.example.json drifted from complete generated "
            "output; rerun the documented build command"
        )
    validate_printed_chapters(fixture_dir, actual_contracts, actual_manifest)
