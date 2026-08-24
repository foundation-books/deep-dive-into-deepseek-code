"""Pure command-plan construction for the NVIDIA capture driver."""

from __future__ import annotations

import argparse
from pathlib import Path

from evidence_types import CapturePlan, CommandPlan, CommandSpec, ExpectedArtifact
from validate_evidence import ValidationFailure


TRACK_ROOT = Path(__file__).resolve().parents[1]
TEACHING_STAGES = (
    "build",
    "correctness",
    "memcheck",
    "initcheck",
    "racecheck",
    "synccheck",
    "timing",
    "ncu",
    "nsys",
)
PROFILE_STAGES = {"ncu", "nsys"}
SANITIZER_STAGES = {"memcheck", "initcheck", "racecheck", "synccheck"}
TOOL_EXECUTABLES = {
    "cuda": ("cmake", "nvcc"),
    "sanitizer": ("compute-sanitizer",),
    "ncu": ("ncu",),
    "nsys": ("nsys",),
}
NCU_BASE_SECTIONS = (
    "SpeedOfLight",
    "LaunchStats",
    "Occupancy",
    "MemoryWorkloadAnalysis",
)
TEACHING_NCU_SECTIONS = NCU_BASE_SECTIONS + (
    "SchedulerStats",
    "WarpStateStats",
    "SpeedOfLight_RooflineChart",
    "SpeedOfLight_HierarchicalSingleRooflineChart",
)


def normalize_teaching_stages(requested: list[str] | None) -> list[str]:
    if not requested:
        return list(TEACHING_STAGES)
    selected = set(requested)
    if selected - set(TEACHING_STAGES):
        unknown = ", ".join(sorted(selected - set(TEACHING_STAGES)))
        raise ValidationFailure(f"unknown teaching stage: {unknown}")
    if selected - {"build"}:
        selected.update({"build", "correctness"})
    if PROFILE_STAGES.intersection(selected):
        selected.update(SANITIZER_STAGES)
        selected.add("timing")
    return [stage for stage in TEACHING_STAGES if stage in selected]


def command_spec(
    label: str,
    argv: list[str],
    cwd: Path,
    stdout: str,
    stderr: str,
    expected: list[ExpectedArtifact] | None = None,
) -> CommandSpec:
    return {
        "label": label,
        "argv": argv,
        "cwd": str(cwd),
        "stdout": stdout,
        "stderr": stderr,
        "expected": expected or [],
    }


def teaching_target(
    arguments: argparse.Namespace, executable: Path, profile: bool
) -> list[str]:
    warmup = 0 if profile else arguments.warmup
    iterations = 1 if profile else arguments.iterations
    target = [
        str(executable),
        "--m",
        str(arguments.m),
        "--n",
        str(arguments.n),
        "--k",
        str(arguments.k),
        "--seed",
        str(arguments.seed),
        "--kernel",
        arguments.kernel,
        "--warmup",
        str(warmup),
        "--iterations",
        str(iterations),
    ]
    if not profile:
        target.append("--correctness-only")
    return target


def sanitizer_commands(
    stage: str,
    target: list[str],
    cwd: Path,
    run_dir: Path,
    report_prefix: str,
) -> list[CommandSpec]:
    report = f"reports/{report_prefix}.{stage}.txt"
    argv = [
        "compute-sanitizer",
        "--tool",
        stage,
        "--target-processes",
        "all",
        "--error-exitcode",
        "86",
        "--log-file",
        str(run_dir / report),
        *target,
    ]
    expected: list[ExpectedArtifact] = [
        {"path": report, "kind": f"compute-sanitizer-{stage}"}
    ]
    return [
        command_spec(
            stage,
            argv,
            cwd,
            f"logs/{stage}.stdout.txt",
            f"logs/{stage}.stderr.txt",
            expected,
        )
    ]


def ncu_commands(
    target: list[str],
    cwd: Path,
    run_dir: Path,
    report_prefix: str,
    kernel_filter: str | None,
    sections: tuple[str, ...] = NCU_BASE_SECTIONS,
) -> list[CommandSpec]:
    report = f"reports/{report_prefix}.ncu-rep"
    summary = "reports/ncu-summary.csv"
    argv = [
        "ncu",
        "--target-processes",
        "all",
    ]
    for section in sections:
        argv.extend(["--section", section])
    argv.extend(
        [
            "--force-overwrite",
            "--export",
            str(run_dir / report),
        ]
    )
    if kernel_filter:
        argv.extend(["--kernel-name", kernel_filter])
    argv.extend(target)
    return [
        command_spec(
            "ncu-capture",
            argv,
            cwd,
            "logs/ncu.stdout.txt",
            "logs/ncu.stderr.txt",
            [{"path": report, "kind": "nsight-compute-report"}],
        ),
        command_spec(
            "ncu-summary",
            [
                "ncu",
                "--import",
                str(run_dir / report),
                "--page",
                "details",
                "--csv",
            ],
            cwd,
            summary,
            "logs/ncu-summary.stderr.txt",
            [{"path": summary, "kind": "nsight-compute-summary"}],
        ),
    ]


def nsys_commands(
    target: list[str], cwd: Path, run_dir: Path, report_prefix: str
) -> list[CommandSpec]:
    stem = f"reports/{report_prefix}"
    report = f"{stem}.nsys-rep"
    summary = "reports/nsys-summary.csv"
    return [
        command_spec(
            "nsys-capture",
            [
                "nsys",
                "profile",
                "--trace=cuda,nvtx,osrt,nccl",
                "--sample=none",
                "--force-overwrite=true",
                "--output",
                str(run_dir / stem),
                *target,
            ],
            cwd,
            "logs/nsys.stdout.txt",
            "logs/nsys.stderr.txt",
            [{"path": report, "kind": "nsight-systems-report"}],
        ),
        command_spec(
            "nsys-summary",
            [
                "nsys",
                "stats",
                "--report",
                "cuda_gpu_kern_sum,nvtx_sum",
                "--format",
                "csv",
                str(run_dir / report),
            ],
            cwd,
            summary,
            "logs/nsys-summary.stderr.txt",
            [{"path": summary, "kind": "nsight-systems-summary"}],
        ),
    ]


def wrapped_stage_commands(
    stage: str,
    target: list[str],
    cwd: Path,
    run_dir: Path,
    report_prefix: str,
    ncu_filter: str | None,
    ncu_sections: tuple[str, ...] = NCU_BASE_SECTIONS,
) -> list[CommandSpec]:
    if stage in {"correctness", "timing"}:
        return [
            command_spec(
                stage,
                target,
                cwd,
                f"logs/{stage}.stdout.jsonl",
                f"logs/{stage}.stderr.txt",
            )
        ]
    if stage in SANITIZER_STAGES:
        return sanitizer_commands(stage, target, cwd, run_dir, report_prefix)
    if stage == "ncu":
        return ncu_commands(
            target, cwd, run_dir, report_prefix, ncu_filter, ncu_sections
        )
    if stage == "nsys":
        return nsys_commands(target, cwd, run_dir, report_prefix)
    raise ValidationFailure(f"unsupported capture stage: {stage}")


def teaching_commands(
    arguments: argparse.Namespace, run_dir: Path, stages: list[str]
) -> CommandPlan:
    build_dir = run_dir / "build"
    executable = build_dir / "profiled_gemm"
    commands: CommandPlan = {}
    if "build" in stages:
        commands["build"] = [
            command_spec(
                "cmake-configure",
                [
                    "cmake",
                    "-S",
                    str(TRACK_ROOT),
                    "-B",
                    str(build_dir),
                    f"-DCMAKE_CUDA_ARCHITECTURES={arguments.cuda_arch}",
                    "-DCMAKE_BUILD_TYPE=RelWithDebInfo",
                ],
                TRACK_ROOT,
                "logs/configure.stdout.txt",
                "logs/configure.stderr.txt",
            ),
            command_spec(
                "cmake-build",
                ["cmake", "--build", str(build_dir), "--parallel"],
                TRACK_ROOT,
                "logs/build.stdout.txt",
                "logs/build.stderr.txt",
                [{"path": "build/profiled_gemm", "kind": "teaching-kernel-binary"}],
            ),
        ]
    normal_target = teaching_target(arguments, executable, profile=False)
    timing_target = normal_target[:-1]
    profile_target = teaching_target(arguments, executable, profile=True)
    for stage in stages:
        if stage != "build":
            if stage in PROFILE_STAGES:
                target = profile_target
            elif stage == "timing":
                target = timing_target
            else:
                target = normal_target
            commands[stage] = wrapped_stage_commands(
                stage,
                target,
                run_dir,
                run_dir,
                "teaching-kernel",
                None,
                TEACHING_NCU_SECTIONS,
            )
    return commands


def component_commands(
    plan: CapturePlan, run_dir: Path, stages: list[str]
) -> CommandPlan:
    target = plan["execution"]["target"]
    target_argv = list(target["argv"])
    cwd = Path(target["cwd"]).resolve()
    ncu_filter = plan["measurement"].get("ncu_kernel_filter")
    if ncu_filter is not None and not isinstance(ncu_filter, str):
        raise ValidationFailure(
            "measurement.ncu_kernel_filter must be a string or null"
        )
    return {
        stage: wrapped_stage_commands(
            stage,
            target_argv,
            cwd,
            run_dir,
            plan["component"],
            ncu_filter,
        )
        for stage in stages
    }
