"""Focused self-tests for public experiment harnesses."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from types import ModuleType


def _load_module(module_name: str, module_path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load import spec for {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def validate_r1_rl_verl_practitioner(repo_root: Path) -> list[str]:
    module_dir = repo_root / "experiments" / "r1_rl_verl_practitioner"
    try:
        reward = _load_module("mini_r1_reward", module_dir / "mini_r1_reward.py")
        reward.self_test()
        toy = _load_module("toy_reward_and_grpo", module_dir / "toy_reward_and_grpo.py")
        record_id = toy.build_payload("self-test").get("record_id")
        if record_id != "CH11_R1_ZERO_TOY_REWARD_GRPO_2026_06_28":
            raise AssertionError(f"R1-Zero record_id changed: {record_id!r}")
    except Exception as exc:
        return [f"r1-rl-verl-practitioner: self-test failed: {exc}"]
    return []


def validate_system_repo_walkthroughs(repo_root: Path) -> list[str]:
    module_path = (
        repo_root
        / "experiments"
        / "system_repo_walkthroughs"
        / "system_repo_walkthroughs.py"
    )
    try:
        module = _load_module("system_repo_walkthroughs", module_path)
        module.self_test()
        direct = subprocess.run(
            [sys.executable, str(module_path), "--help"],
            cwd=repo_root,
            capture_output=True,
            check=False,
            text=True,
        )
        if direct.returncode != 0:
            raise RuntimeError(
                "direct --help failed: "
                + (direct.stderr.strip() or direct.stdout.strip())
            )
    except Exception as exc:
        return [f"system-repo-walkthroughs: self-test failed: {exc}"]

    contracts_path = module_path.with_name("system_repo_contracts.example.json")
    manifest_path = module_path.with_name("source_surface_manifest.example.json")
    contracts = json.loads(contracts_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_contracts = {
        "serving_stack",
        "flashmla",
        "deepgemm",
        "deepep",
        "eplb",
        "dualpipe",
        "threefs",
    }
    actual_contracts = set(contracts.get("contracts", {}))
    if actual_contracts != expected_contracts:
        return [
            "system-repo-walkthroughs: contract keys changed: "
            f"{sorted(actual_contracts)}"
        ]
    if len(manifest.get("surfaces", [])) < 7:
        return ["system-repo-walkthroughs: expected at least seven surfaces"]
    return []
