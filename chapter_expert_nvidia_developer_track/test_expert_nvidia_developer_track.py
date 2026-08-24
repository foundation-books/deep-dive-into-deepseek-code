#!/usr/bin/env python3
"""CUDA-free contract tests for the expert NVIDIA companion."""

from __future__ import annotations

from argparse import Namespace
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import capture_commands  # noqa: E402
import capture_profile  # noqa: E402
import capture_runtime  # noqa: E402
from nvidia_test_fixtures import (  # noqa: E402
    load_json,
    positive_manifest,
    teaching_observation,
)
import validate_evidence  # noqa: E402


class FakeRunner:
    def run(
        self,
        argv: list[str],
        cwd: Path,
        environment: dict[str, str],
        stdout_path: Path,
        stderr_path: Path,
        timeout: float,
    ) -> dict[str, object]:
        del cwd, environment, timeout
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        stderr_path.parent.mkdir(parents=True, exist_ok=True)
        stdout_path.write_text("{}\n", encoding="utf-8")
        stderr_path.write_text("diagnostic\n", encoding="utf-8")
        return {"return_code": 0, "elapsed_seconds": 0.01, "timed_out": False}


class InventoryTests(unittest.TestCase):
    def test_required_inventory_exists(self) -> None:
        required = {
            ".gitignore",
            "CMakeLists.txt",
            "README.md",
            "src/profiled_gemm.cu",
            "scripts/capture_profile.sh",
            "scripts/capture_profile.py",
            "scripts/capture_commands.py",
            "scripts/capture_runtime.py",
            "scripts/evidence_io.py",
            "scripts/evidence_types.py",
            "scripts/evidence_validation_helpers.py",
            "scripts/teaching_capture_validation.py",
            "scripts/validate_evidence.py",
            "evidence/evidence-manifest.schema.json",
            "evidence/evidence-manifest.pending.example.json",
            "evidence/lab-protocols.json",
        }
        self.assertEqual(
            [], sorted(path for path in required if not (ROOT / path).is_file())
        )

    def test_generated_outputs_are_ignored_and_absent(self) -> None:
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
        for token in ("build/", "runs/", "*.ncu-rep", "*.nsys-rep"):
            self.assertIn(token, ignored)
        raw_suffixes = {".ncu-rep", ".nsys-rep", ".cubin", ".sass", ".ptx"}
        committed = [
            path
            for path in ROOT.rglob("*")
            if path.is_file() and path.suffix in raw_suffixes
        ]
        self.assertEqual([], committed)


class SourceContractTests(unittest.TestCase):
    def test_cmake_requires_explicit_architecture_and_line_information(self) -> None:
        source = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
        for token in (
            "CMAKE_CUDA_ARCHITECTURES",
            "native|all|all-major",
            "^[0-9]+(-real|-virtual)?$",
            "-lineinfo",
            "CUDA::nvtx3",
            "CUDA::nvToolsExt",
        ):
            self.assertIn(token, source)
        self.assertNotIn("--use_fast_math", source)

    def test_cuda_source_has_oracle_kernels_checks_and_named_ranges(self) -> None:
        source = (ROOT / "src" / "profiled_gemm.cu").read_text(encoding="utf-8")
        for token in (
            "profiled_gemm_naive",
            "profiled_gemm_tiled",
            "cpu_reference",
            "CUDA_CHECK",
            "--correctness-only",
            'NvtxRange initialization_range("initialization")',
            'NvtxRange warmup_range("warmup")',
            'NvtxRange measurement_range("measurement")',
            'NvtxRange validation_range("validation")',
            "std::numeric_limits<int>::max()",
            'std::cout << "null"',
            "finite_errors",
        ):
            self.assertIn(token, source)
        tiled = source.split("__global__ void profiled_gemm_tiled", 1)[1].split(
            "void launch_kernel", 1
        )[0]
        self.assertEqual(2, tiled.count("__syncthreads()"))
        self.assertNotIn("return;", tiled)
        self.assertIn("row < m && a_column < k", tiled)
        self.assertIn("b_row < k && column < n", tiled)

    def test_capture_code_never_uses_a_shell_command_string(self) -> None:
        runtime = (SCRIPTS / "capture_runtime.py").read_text(encoding="utf-8")
        wrapper = (SCRIPTS / "capture_profile.sh").read_text(encoding="utf-8")
        self.assertIn("shell=False", runtime)
        self.assertNotIn("shell=True", runtime)
        self.assertNotIn("eval ", wrapper)
        self.assertNotIn("bash -c", wrapper)


class EvidenceValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = load_json("lab-protocols.json")

    def test_schema_catalog_and_pending_example_are_valid(self) -> None:
        schema = load_json("evidence-manifest.schema.json")
        self.assertEqual(
            "https://json-schema.org/draft/2020-12/schema", schema["$schema"]
        )
        self.assertEqual([], validate_evidence.validate_protocol_catalog(self.catalog))
        pending = load_json("evidence-manifest.pending.example.json")
        self.assertEqual([], validate_evidence.validate_manifest(pending))
        self.assertEqual([], pending["measurement"]["observations"])
        self.assertEqual([], pending["artifacts"])
        self.assertEqual("protocol_only", pending["claim"]["admission"])
        serialized = json.dumps(pending, allow_nan=False).lower()
        self.assertNotIn("nan", serialized)
        self.assertNotIn("infinity", serialized)

    def test_catalog_has_all_cards_and_unprofiled_timing(self) -> None:
        protocols = self.catalog["protocols"]
        self.assertEqual(
            {"deepgemm", "flashmla", "deepep", "tensorrt-llm"}, set(protocols)
        )
        for protocol in protocols.values():
            self.assertIn("correctness", protocol["default_stages"])
            self.assertIn("timing", protocol["default_stages"])
            self.assertEqual([], protocol["template"]["measurement"]["observations"])
            self.assertEqual(
                "protocol_only", protocol["template"]["claim"]["admission"]
            )

    def test_positive_manifest_and_cross_references(self) -> None:
        manifest = positive_manifest()
        self.assertEqual([], validate_evidence.validate_manifest(manifest))
        broken = deepcopy(manifest)
        broken["stages"][0]["artifacts"] = ["missing"]
        self.assertTrue(
            any(
                "does not resolve" in error
                for error in validate_evidence.validate_manifest(broken)
            )
        )
        broken = deepcopy(manifest)
        broken["artifacts"][0]["produced_by"] = "unknown-stage"
        self.assertTrue(
            any(
                "produced_by" in error
                for error in validate_evidence.validate_manifest(broken)
            )
        )

    def test_validator_rejects_unsafe_values(self) -> None:
        cases = []
        traversal = deepcopy(positive_manifest())
        traversal["artifacts"][0]["path"] = "../report.txt"
        cases.append(traversal)
        boolean_size = deepcopy(positive_manifest())
        boolean_size["artifacts"][0]["bytes"] = True
        cases.append(boolean_size)
        secret = deepcopy(positive_manifest())
        secret["execution"]["environment"] = {
            "API_TOKEN": "redacted-is-still-forbidden"
        }
        cases.append(secret)
        revision = deepcopy(positive_manifest())
        revision["artifact"]["sources"] = [
            {"expected_revision": "a", "observed_revision": "b"}
        ]
        cases.append(revision)
        pending_result = load_json("evidence-manifest.pending.example.json")
        pending_result["measurement"]["observations"] = [{"milliseconds": 1.0}]
        cases.append(pending_result)
        for manifest in cases:
            self.assertNotEqual([], validate_evidence.validate_manifest(manifest))

    def test_validator_rejects_unclosed_evidence_states(self) -> None:
        evidence_free = deepcopy(positive_manifest())
        evidence_free["stages"] = []
        evidence_free["artifacts"] = []
        evidence_free["measurement"]["observations"] = []

        failed_command = deepcopy(positive_manifest())
        failed_command["stages"][0]["commands"][0]["return_code"] = 1

        wrong_schema = deepcopy(positive_manifest())
        wrong_schema["schema_version"] = 99

        extra_field = deepcopy(positive_manifest())
        extra_field["unexpected"] = True

        reviewed_without_evidence = deepcopy(evidence_free)
        reviewed_without_evidence["status"] = "reviewed"
        reviewed_without_evidence["claim"].update(
            {
                "admission": "reviewed_claim",
                "supported_statement": "reviewed text without supporting evidence",
                "review": {"who": "fixture"},
            }
        )

        for manifest in (
            evidence_free,
            failed_command,
            wrong_schema,
            extra_field,
            reviewed_without_evidence,
        ):
            self.assertNotEqual([], validate_evidence.validate_manifest(manifest))


class CommandPlanTests(unittest.TestCase):
    def test_relative_target_is_resolved_against_declared_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target_cwd = Path(temporary)
            (target_cwd / "probe").write_text("fixture\n", encoding="utf-8")
            self.assertEqual(
                [],
                capture_runtime.missing_executables([], False, ["./probe"], target_cwd),
            )

    def test_teaching_dry_run_is_non_evidence_and_gated(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "not-created"
            output = io.StringIO()
            with redirect_stdout(output):
                status = capture_profile.main(
                    [
                        "teaching",
                        "--run-dir",
                        str(run_dir),
                        "--cuda-arch",
                        "90",
                        "--m",
                        "129",
                        "--n",
                        "131",
                        "--k",
                        "127",
                        "--stage",
                        "ncu",
                        "--dry-run",
                    ]
                )
            plan = json.loads(output.getvalue())
            self.assertEqual(0, status)
            self.assertFalse(plan["evidence"])
            self.assertFalse(run_dir.exists())
            self.assertEqual(
                set(capture_commands.TEACHING_STAGES[:-1]), set(plan["stages"])
            )
            correctness = plan["stages"]["correctness"][0]["argv"]
            timing = plan["stages"]["timing"][0]["argv"]
            self.assertIn("--correctness-only", correctness)
            self.assertNotIn("--correctness-only", timing)
            self.assertNotIn("--correctness-only", plan["stages"]["ncu"][0]["argv"])
            ncu_argv = plan["stages"]["ncu"][0]["argv"]
            ncu_sections = [
                ncu_argv[index + 1]
                for index, value in enumerate(ncu_argv)
                if value == "--section"
            ]
            self.assertEqual(list(capture_commands.TEACHING_NCU_SECTIONS), ncu_sections)

    def test_component_reports_are_rooted_in_run_directory_without_duplicates(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary) / "run"
            commands = capture_commands.wrapped_stage_commands(
                "ncu",
                ["python3", "probe.py"],
                Path(temporary),
                run_dir,
                "deepgemm",
                "kernel_regex",
            )
            capture_argv = commands[0]["argv"]
            summary_argv = commands[1]["argv"]
            report = str(run_dir / "reports/deepgemm.ncu-rep")
            self.assertIn(report, capture_argv)
            self.assertIn(report, summary_argv)
            self.assertNotIn("SchedulerStats", capture_argv)
            self.assertNotIn("SpeedOfLight_RooflineChart", capture_argv)
            self.assertEqual(
                "reports/ncu-summary.csv", commands[1]["expected"][0]["path"]
            )

    def test_fake_runner_produces_closed_stage_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary)
            specification = capture_commands.command_spec(
                "correctness",
                ["fake-target", "--correctness-only"],
                run_dir,
                "logs/out.jsonl",
                "logs/err.txt",
            )
            stage, artifacts = capture_runtime.execute_stage(
                "correctness", [specification], run_dir, {}, 1.0, FakeRunner()
            )
            self.assertEqual("passed", stage["status"])
            self.assertEqual(
                {item["id"] for item in artifacts}, set(stage["artifacts"])
            )
            self.assertTrue(
                all(item["produced_by"] == "correctness" for item in artifacts)
            )

    def test_teaching_finalization_resolves_source_and_observations(self) -> None:
        arguments = Namespace(
            m=17,
            n=19,
            k=23,
            kernel="tiled",
            cuda_arch=90,
            seed=17,
            warmup=2,
            iterations=5,
        )
        manifest = capture_runtime.teaching_manifest(arguments)
        with tempfile.TemporaryDirectory() as temporary:
            run_dir = Path(temporary)
            (run_dir / "logs").mkdir()
            correctness = teaching_observation(
                arguments, mode="correctness-only", milliseconds=None
            )
            timing = teaching_observation(arguments, mode="timed", milliseconds=0.25)
            (run_dir / "logs/correctness.stdout.jsonl").write_text(
                json.dumps(correctness) + "\n", encoding="utf-8"
            )
            (run_dir / "logs/timing.stdout.jsonl").write_text(
                json.dumps(timing) + "\n", encoding="utf-8"
            )
            capture_runtime.finalize_teaching_capture(
                manifest, run_dir, ["correctness", "timing"]
            )
        source = manifest["artifact"]["sources"][0]
        self.assertEqual(source["expected_revision"], source["observed_revision"])
        self.assertEqual("fixture-device", manifest["execution"]["device"]["name"])
        self.assertEqual(
            ["correctness", "unprofiled_timing"],
            [item["kind"] for item in manifest["measurement"]["observations"]],
        )
        self.assertEqual(
            ["profiled_gemm_tiled"], manifest["execution"]["selected_symbols"]
        )

    def test_print_plan_never_claims_evidence(self) -> None:
        for protocol in ("deepgemm", "flashmla", "deepep", "tensorrt-llm"):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(
                    0, capture_profile.main(["print-plan", "--protocol", protocol])
                )
            plan = json.loads(output.getvalue())
            self.assertEqual("capture_plan_template", plan["record_kind"])
            self.assertEqual("protocol_only", plan["claim"]["admission"])
            self.assertEqual([], plan["measurement"]["observations"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
