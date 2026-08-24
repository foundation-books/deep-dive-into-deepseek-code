"""Structural types shared by the NVIDIA evidence capture tools."""

from __future__ import annotations

from typing import TypedDict


EvidenceObject = dict[str, object]


class ValidationFailure(ValueError):
    """Raised when an evidence document violates the local contract."""


class ArtifactRecord(TypedDict):
    id: str
    kind: str
    path: str
    sha256: str
    bytes: int
    produced_by: str


class ExpectedArtifact(TypedDict):
    path: str
    kind: str


class CommandSpec(TypedDict):
    label: str
    argv: list[str]
    cwd: str
    stdout: str
    stderr: str
    expected: list[ExpectedArtifact]


CommandPlan = dict[str, list[CommandSpec]]


class CaptureTarget(TypedDict):
    argv: list[str]
    cwd: str
    environment: dict[str, str]


class CaptureExecution(TypedDict):
    target: CaptureTarget


class CaptureSettings(TypedDict):
    stages: list[str]


class CapturePlan(TypedDict):
    component: str
    pending_marker: str
    claim_boundary: str
    semantic: EvidenceObject
    artifact: EvidenceObject
    execution: CaptureExecution
    measurement: EvidenceObject
    capture: CaptureSettings


class ProtocolDefinition(TypedDict):
    pending_marker: str
    claim_boundary: str
    required_paths: list[str]
    template: EvidenceObject


class ProtocolCatalog(TypedDict):
    protocols: dict[str, ProtocolDefinition]


class RunOutcome(TypedDict):
    return_code: int
    elapsed_seconds: float
    timed_out: bool


class ToolVersion(TypedDict):
    available: bool
    path: str | None
    version: str | None


class DoctorPayload(TypedDict):
    record_kind: str
    evidence: bool
    tools: dict[str, ToolVersion]


class CommandOutcome(TypedDict):
    label: str
    argv: list[str]
    return_code: int
    elapsed_seconds: float


class StageRecord(TypedDict):
    name: str
    status: str
    commands: list[CommandOutcome]
    artifacts: list[str]
    reason: str | None


class EvidenceManifest(TypedDict):
    schema_version: int
    record_kind: str
    record_id: str
    component: str
    pending_marker: str
    status: str
    claim_boundary: str
    semantic: EvidenceObject
    artifact: EvidenceObject
    execution: EvidenceObject
    measurement: EvidenceObject
    claim: EvidenceObject
    stages: list[StageRecord]
    artifacts: list[ArtifactRecord]


class ObservationResult(TypedDict, total=False):
    correct: bool
    milliseconds: float | None


class TeachingObservation(TypedDict, total=False):
    record_kind: str
    results: list[ObservationResult]
    device: object
    compute_capability: object
    launch: object
