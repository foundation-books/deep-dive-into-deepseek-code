# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: book/_maintenance/python_readability_baseline.py
"""Schema and aggregate debt contract for Python readability baselines."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess


@dataclass(frozen=True)
class ReadabilityDebtCeiling:
    """Maximum number of legacy exemptions allowed in each baseline category."""

    file_lines: int
    function_lines: int
    branch_points: int
    nested_defs: int


@dataclass(frozen=True)
class ReadabilityBaseline:
    file_lines: dict[str, int]
    function_lines: dict[str, dict[str, int]]
    branch_points: dict[str, dict[str, int]]
    nested_defs: dict[str, int]
    debt_ceiling: ReadabilityDebtCeiling | None


EMPTY_BASELINE = ReadabilityBaseline({}, {}, {}, {}, None)
DEBT_FIELDS = ("file_lines", "function_lines", "branch_points", "nested_defs")
DebtItem = tuple[str, str, str | None]


def _positive_limits(raw: object, field: str) -> dict[str, int]:
    if not isinstance(raw, dict):
        raise ValueError(f"{field} must be an object")
    limits: dict[str, int] = {}
    for name, value in raw.items():
        if not isinstance(name, str) or not name:
            raise ValueError(f"{field} keys must be non-empty strings")
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValueError(f"{field}.{name} must be a positive integer")
        limits[Path(name).as_posix()] = value
    return limits


def _nested_limits(raw: object, field: str) -> dict[str, dict[str, int]]:
    if not isinstance(raw, dict):
        raise ValueError(f"{field} must be an object")
    limits: dict[str, dict[str, int]] = {}
    for filename, values in raw.items():
        if not isinstance(filename, str) or not filename:
            raise ValueError(f"{field} keys must be non-empty paths")
        limits[Path(filename).as_posix()] = _positive_limits(
            values, f"{field}.{filename}"
        )
    return limits


def _nonnegative_integer(raw: object, field: str) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool) or raw < 0:
        raise ValueError(f"{field} must be a non-negative integer")
    return raw


def _debt_ceiling(raw: object) -> ReadabilityDebtCeiling:
    if not isinstance(raw, dict):
        raise ValueError("debt_ceiling must be an object")
    fields = {"file_lines", "function_lines", "branch_points", "nested_defs"}
    unexpected = sorted(set(raw) - fields)
    missing = sorted(fields - set(raw))
    if unexpected:
        raise ValueError(f"unexpected debt_ceiling fields: {', '.join(unexpected)}")
    if missing:
        raise ValueError(f"missing debt_ceiling fields: {', '.join(missing)}")
    return ReadabilityDebtCeiling(
        file_lines=_nonnegative_integer(raw["file_lines"], "debt_ceiling.file_lines"),
        function_lines=_nonnegative_integer(
            raw["function_lines"], "debt_ceiling.function_lines"
        ),
        branch_points=_nonnegative_integer(
            raw["branch_points"], "debt_ceiling.branch_points"
        ),
        nested_defs=_nonnegative_integer(
            raw["nested_defs"], "debt_ceiling.nested_defs"
        ),
    )


def parse_baseline(raw: object) -> ReadabilityBaseline:
    """Validate and normalize a decoded readability baseline."""

    if not isinstance(raw, dict):
        raise ValueError("baseline root must be an object")
    fields = {
        "file_lines",
        "function_lines",
        "branch_points",
        "nested_defs",
        "debt_ceiling",
    }
    unexpected = sorted(set(raw) - fields)
    if unexpected:
        raise ValueError(f"unexpected baseline fields: {', '.join(unexpected)}")
    return ReadabilityBaseline(
        file_lines=_positive_limits(raw.get("file_lines", {}), "file_lines"),
        function_lines=_nested_limits(raw.get("function_lines", {}), "function_lines"),
        branch_points=_nested_limits(raw.get("branch_points", {}), "branch_points"),
        nested_defs=_positive_limits(raw.get("nested_defs", {}), "nested_defs"),
        debt_ceiling=(
            _debt_ceiling(raw["debt_ceiling"]) if "debt_ceiling" in raw else None
        ),
    )


def load_baseline(path: Path | None) -> ReadabilityBaseline:
    if path is None:
        return EMPTY_BASELINE
    return parse_baseline(json.loads(path.read_text(encoding="utf-8")))


def baseline_debt_counts(baseline: ReadabilityBaseline) -> ReadabilityDebtCeiling:
    """Count legacy exemptions, treating each function exemption as one debt item."""

    return ReadabilityDebtCeiling(
        file_lines=len(baseline.file_lines),
        function_lines=sum(len(limits) for limits in baseline.function_lines.values()),
        branch_points=sum(len(limits) for limits in baseline.branch_points.values()),
        nested_defs=len(baseline.nested_defs),
    )


def baseline_debt_ceiling_failures(baseline: ReadabilityBaseline) -> list[str]:
    """Require baseline edits to reduce, never silently replenish, legacy debt."""

    ceiling = baseline.debt_ceiling
    if ceiling is None:
        return []
    counts = baseline_debt_counts(baseline)
    failures: list[str] = []
    for field in DEBT_FIELDS:
        count = getattr(counts, field)
        limit = getattr(ceiling, field)
        label = field.replace("_", " ")
        if count > limit:
            failures.append(
                f"readability baseline has {count} {label} debt item(s); "
                f"debt ceiling is {limit}"
            )
        elif count < limit:
            failures.append(
                f"readability baseline {label} debt improved to {count} item(s) "
                f"below its ceiling of {limit}; lower the debt ceiling"
            )
    return failures


def baseline_debt_items(baseline: ReadabilityBaseline) -> dict[DebtItem, int]:
    """Flatten baseline exemptions so revisions can be compared item by item."""

    items: dict[DebtItem, int] = {}
    for path, limit in baseline.file_lines.items():
        items[("file_lines", path, None)] = limit
    for field in ("function_lines", "branch_points"):
        for path, limits in getattr(baseline, field).items():
            for function_name, limit in limits.items():
                items[(field, path, function_name)] = limit
    for path, limit in baseline.nested_defs.items():
        items[("nested_defs", path, None)] = limit
    return items


def _debt_item_label(item: DebtItem) -> str:
    field, path, function_name = item
    metric = field.replace("_", " ")
    if function_name is None:
        return f"{path}: {metric}"
    return f"{path}: function {function_name} {metric}"


def baseline_retirement_failures(
    previous: ReadabilityBaseline,
    current: ReadabilityBaseline,
    touched_paths: set[str],
) -> list[str]:
    """Prevent debt swaps and require touched debt-bearing files to improve."""

    old_items = baseline_debt_items(previous)
    new_items = baseline_debt_items(current)
    failures: list[str] = []
    for item in sorted(new_items.keys() - old_items.keys()):
        failures.append(f"{_debt_item_label(item)} adds a new debt exemption")
    for item in sorted(old_items.keys() & new_items.keys()):
        if new_items[item] > old_items[item]:
            failures.append(
                f"{_debt_item_label(item)} raises its debt limit from "
                f"{old_items[item]} to {new_items[item]}"
            )

    for path in sorted(touched_paths):
        path_items = {item for item in old_items if item[1] == path}
        if path_items and not any(
            item not in new_items or new_items[item] < old_items[item]
            for item in path_items
        ):
            failures.append(
                f"{path}: changed while carrying readability debt; lower or remove "
                "at least one baseline exemption"
            )
    return failures


def _git_output(repo_root: Path, arguments: list[str]) -> bytes:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_root), *arguments],
            check=True,
            capture_output=True,
        )
    except FileNotFoundError as exc:
        raise ValueError("git is required for readability debt retirement") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(detail or "git could not inspect the retirement base") from exc
    return result.stdout


def changed_paths_since(repo_root: Path, revision: str) -> set[str]:
    """Return normalized worktree paths changed since a verified revision."""

    if not revision or revision.startswith("-"):
        raise ValueError("comparison base must be a Git revision, not an option")
    resolved_revision = (
        _git_output(repo_root, ["rev-parse", "--verify", f"{revision}^{{commit}}"])
        .decode("ascii")
        .strip()
    )
    changed_raw = _git_output(
        repo_root,
        ["diff", "--name-only", "--no-renames", "-z", resolved_revision, "--"],
    )
    untracked_raw = _git_output(
        repo_root, ["ls-files", "--others", "--exclude-standard", "-z", "--"]
    )
    try:
        return {
            Path(path).as_posix()
            for path in (changed_raw + untracked_raw).decode("utf-8").split("\0")
            if path
        }
    except UnicodeDecodeError as exc:
        raise ValueError("changed Git paths must be UTF-8") from exc


def baseline_retirement_failures_since(
    current: ReadabilityBaseline,
    baseline_path: Path,
    repo_root: Path,
    revision: str,
    selected_paths: set[str],
) -> list[str]:
    """Compare the worktree baseline and touched paths with a Git revision."""

    if not revision or revision.startswith("-"):
        raise ValueError("retirement base must be a Git revision, not an option")
    resolved_revision = (
        _git_output(repo_root, ["rev-parse", "--verify", f"{revision}^{{commit}}"])
        .decode("ascii")
        .strip()
    )
    try:
        relative_baseline = baseline_path.resolve().relative_to(repo_root.resolve())
    except ValueError as exc:
        raise ValueError("readability baseline must be inside the repository") from exc
    previous_raw = _git_output(
        repo_root, ["show", f"{resolved_revision}:{relative_baseline.as_posix()}"]
    )
    try:
        previous = parse_baseline(json.loads(previous_raw.decode("utf-8")))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(
            f"invalid baseline at retirement base {revision}: {exc}"
        ) from exc
    touched_paths = changed_paths_since(repo_root, resolved_revision)
    return baseline_retirement_failures(
        previous, current, touched_paths & selected_paths
    )
