"""Atomic JSON and artifact-record I/O for NVIDIA evidence packets."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import cast

from evidence_types import ArtifactRecord, EvidenceObject, ValidationFailure


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number: {value}")


def load_json(path: Path) -> EvidenceObject:
    with path.open(encoding="utf-8") as handle:
        value: object = json.load(handle, parse_constant=_reject_json_constant)
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ValidationFailure(f"{path}: top-level JSON value must be an object")
    return cast(EvidenceObject, value)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(value, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
        temporary = Path(handle.name)
    os.replace(temporary, path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def artifact_record(
    path: Path, run_dir: Path, kind: str, produced_by: str
) -> ArtifactRecord:
    relative = path.resolve().relative_to(run_dir.resolve()).as_posix()
    return {
        "id": relative.replace("/", ":"),
        "kind": kind,
        "path": relative,
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "produced_by": produced_by,
    }
