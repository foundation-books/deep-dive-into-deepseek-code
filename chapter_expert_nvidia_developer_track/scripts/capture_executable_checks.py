"""Executable availability checks for the NVIDIA capture driver."""

from __future__ import annotations

from pathlib import Path
import shutil

from capture_commands import SANITIZER_STAGES, TOOL_EXECUTABLES


def required_executables(stages: list[str], teaching: bool) -> set[str]:
    required = set(TOOL_EXECUTABLES["cuda"] if teaching else ())
    if SANITIZER_STAGES.intersection(stages):
        required.update(TOOL_EXECUTABLES["sanitizer"])
    if "ncu" in stages:
        required.update(TOOL_EXECUTABLES["ncu"])
    if "nsys" in stages:
        required.update(TOOL_EXECUTABLES["nsys"])
    return required


def missing_executables(
    stages: list[str],
    teaching: bool,
    target: list[str],
    target_cwd: Path | None = None,
) -> list[str]:
    required = required_executables(stages, teaching)
    if not teaching and target:
        executable = target[0]
        if "/" not in executable:
            required.add(executable)
        else:
            executable_path = Path(executable).expanduser()
            if not executable_path.is_absolute() and target_cwd is not None:
                executable_path = target_cwd / executable_path
            if not executable_path.is_file():
                return [executable]
    return sorted(name for name in required if shutil.which(name) is None)
