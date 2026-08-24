#!/usr/bin/env python3
"""Regression checks for NVIDIA evidence identity and observation validation."""

from __future__ import annotations

from argparse import Namespace
import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))

import capture_runtime  # noqa: E402
from nvidia_test_fixtures import (  # noqa: E402
    load_json,
    positive_manifest,
    positive_plan,
    teaching_observation,
)
import validate_evidence  # noqa: E402


class EvidenceValidationRegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = load_json("lab-protocols.json")

    def test_plan_schema_and_manifest_identity_are_enforced(self) -> None:
        plan = positive_plan(self.catalog)
        self.assertEqual([], validate_evidence.validate_plan(plan, self.catalog))
        plan["schema_version"] = 99
        self.assertIn(
            "plan: schema_version must be 1",
            validate_evidence.validate_plan(plan, self.catalog),
        )

        for field in ("record_id", "pending_marker", "claim_boundary"):
            manifest = positive_manifest()
            manifest[field] = ""
            self.assertTrue(
                any(
                    field in error
                    for error in validate_evidence.validate_manifest(manifest)
                )
            )

    def test_malformed_cross_reference_fields_return_errors(self) -> None:
        malformed_id = positive_manifest()
        malformed_id["artifacts"][0]["id"] = []
        self.assertTrue(validate_evidence.validate_manifest(malformed_id))

        malformed_references = positive_manifest()
        malformed_references["stages"][0]["artifacts"] = 7
        self.assertTrue(validate_evidence.validate_manifest(malformed_references))

    def test_teaching_finalization_rejects_mismatched_observations(self) -> None:
        arguments = Namespace(
            m=129,
            n=131,
            k=127,
            kernel="tiled",
            cuda_arch=90,
            seed=17,
            warmup=2,
            iterations=5,
        )
        wrong_shape = teaching_observation(
            arguments, mode="correctness-only", milliseconds=None
        )
        wrong_shape["shape"] = {"m": 1, "n": 1, "k": 1}
        wrong_mode = teaching_observation(arguments, mode="timed", milliseconds=None)
        wrong_kernel = teaching_observation(
            arguments, mode="correctness-only", milliseconds=None
        )
        wrong_kernel["results"][0]["kernel"] = "naive"
        correctness = teaching_observation(
            arguments, mode="correctness-only", milliseconds=None
        )
        negative_timing = teaching_observation(
            arguments, mode="timed", milliseconds=-7.0
        )
        wrong_device = teaching_observation(arguments, mode="timed", milliseconds=0.25)
        wrong_device["device"] = "different-device"

        cases = (
            (wrong_shape, None, "shape"),
            (wrong_mode, None, "mode"),
            (wrong_kernel, None, "kernels"),
            (correctness, negative_timing, "milliseconds"),
            (correctness, wrong_device, "device differs"),
        )
        for correctness_record, timing_record, message in cases:
            with (
                self.subTest(message=message),
                tempfile.TemporaryDirectory() as temporary,
            ):
                run_dir = Path(temporary)
                (run_dir / "logs").mkdir()
                (run_dir / "logs/correctness.stdout.jsonl").write_text(
                    json.dumps(correctness_record) + "\n", encoding="utf-8"
                )
                stages = ["correctness"]
                if timing_record is not None:
                    (run_dir / "logs/timing.stdout.jsonl").write_text(
                        json.dumps(timing_record) + "\n", encoding="utf-8"
                    )
                    stages.append("timing")
                with self.assertRaisesRegex(
                    validate_evidence.ValidationFailure, message
                ):
                    capture_runtime.finalize_teaching_capture(
                        capture_runtime.teaching_manifest(arguments), run_dir, stages
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
