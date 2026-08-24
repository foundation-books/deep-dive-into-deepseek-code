#!/usr/bin/env python3
# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/r1_rl_verl_practitioner/toy_reward_and_grpo.py
"""Generate deterministic R1-Zero toy reward and GRPO records."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import json
import math
import operator
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RewardCandidate:
    id: str
    extracted_answer: str
    accuracy: int
    format: int


CANDIDATES: tuple[RewardCandidate, ...] = (
    RewardCandidate(id="o1", extracted_answer="17", accuracy=1, format=1),
    RewardCandidate(id="o2", extracted_answer="32", accuracy=0, format=1),
    RewardCandidate(id="o3", extracted_answer="", accuracy=0, format=0),
    RewardCandidate(id="o4", extracted_answer="17", accuracy=1, format=0),
)


def group_stats(values: list[float]) -> dict[str, Any]:
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    sigma = math.sqrt(variance)
    if sigma == 0:
        advantages = [0.0 for _ in values]
    else:
        advantages = [(value - mean) / sigma for value in values]
    return {
        "mean": round(mean, 6),
        "population_std": round(sigma, 6),
        "advantages": [round(value, 6) for value in advantages],
    }


def reward_rows(format_weight: float) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for candidate in CANDIDATES:
        reward = candidate.accuracy + format_weight * candidate.format
        rows.append(
            {
                "candidate": candidate.id,
                "extracted_answer": candidate.extracted_answer or "empty",
                "accuracy_reward": candidate.accuracy,
                "format_reward": candidate.format,
                "total_reward": round(float(reward), 6),
            }
        )
    stats = group_stats([row["total_reward"] for row in rows])
    for row, advantage in zip(rows, stats["advantages"], strict=True):
        row["advantage"] = advantage
    return rows, stats


def format_ablation() -> list[dict[str, Any]]:
    with_format, _ = reward_rows(0.1)
    without_format, _ = reward_rows(0.0)
    without_by_id = {row["candidate"]: row["total_reward"] for row in without_format}
    rows: list[dict[str, Any]] = []
    for rank, row in enumerate(
        sorted(with_format, key=operator.itemgetter("total_reward"), reverse=True),
        start=1,
    ):
        rows.append(
            {
                "rank_with_format": rank,
                "candidate": row["candidate"],
                "reward_lambda_0_1": row["total_reward"],
                "reward_lambda_0": without_by_id[row["candidate"]],
                "interpretation": (
                    "format separates correct tagged from correct untagged"
                    if row["candidate"] == "o1"
                    else "accuracy still dominates the ranking"
                ),
            }
        )
    return rows


def unit_test_reward_rows() -> list[dict[str, Any]]:
    return [
        {
            "candidate": "general_square_plus_one",
            "visible_tests_passed": 3,
            "hidden_tests_passed": 3,
            "visible_reward": 1,
            "hidden_acceptance": 1,
            "failure_class": "none",
        },
        {
            "candidate": "visible_case_shortcut",
            "visible_tests_passed": 3,
            "hidden_tests_passed": 1,
            "visible_reward": 1,
            "hidden_acceptance": 0,
            "failure_class": "visible-test-overfit",
        },
        {
            "candidate": "parse_error",
            "visible_tests_passed": 0,
            "hidden_tests_passed": 0,
            "visible_reward": 0,
            "hidden_acceptance": 0,
            "failure_class": "malformed-output",
        },
    ]


def pass_at_one_record() -> dict[str, Any]:
    outcomes = [1, 1, 0, 1, 1, 0, 1, 1, 1, 0, 1, 1, 0, 1, 1, 0]
    answers = ["17"] * 11 + ["32"] * 3 + ["empty"] * 2
    correct = sum(outcomes)
    return {
        "sample_count": len(outcomes),
        "correct_count": correct,
        "pass_at_one": round(correct / len(outcomes), 6),
        "consensus_answer": "17",
        "answer_counts": {
            "17": answers.count("17"),
            "32": answers.count("32"),
            "empty": answers.count("empty"),
        },
        "interpretation": (
            "pass@1 averages independent accepted samples; consensus asks "
            "which extracted answer wins an aggregation rule"
        ),
    }


def build_payload(command: str) -> dict[str, Any]:
    reward_table, stats = reward_rows(0.1)
    return {
        "record_id": "CH11_R1_ZERO_TOY_REWARD_GRPO_2026_06_28",
        "source_boundary": (
            "Deterministic toy harness for chapter arithmetic; not a "
            "DeepSeek R1-Zero training reproduction."
        ),
        "command": command,
        "toy_reward_table": reward_table,
        "toy_reward_stats": stats,
        "format_ablation": format_ablation(),
        "unit_test_reward": unit_test_reward_rows(),
        "pass_at_one": pass_at_one_record(),
    }


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(output_dir: Path, payload: dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "toy_reward_and_grpo.json"
    json_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_csv(output_dir / "reward_table.csv", payload["toy_reward_table"])
    write_csv(output_dir / "format_ablation.csv", payload["format_ablation"])
    write_csv(output_dir / "unit_test_reward.csv", payload["unit_test_reward"])


def reward_advantage_frame(pd: Any, payload: dict[str, Any]) -> Any:
    rows: list[dict[str, Any]] = []
    for row in payload["toy_reward_table"]:
        candidate = row["candidate"]
        signal = "reinforce" if row["advantage"] > 0 else "suppress"
        for metric, value, offset, label in (
            ("total reward r", row["total_reward"], 0.08, f"{row['total_reward']:.1f}"),
            (
                "group advantage A",
                row["advantage"],
                0.11 if row["advantage"] >= 0 else -0.13,
                f"{row['advantage']:+.2f}",
            ),
        ):
            rows.append(
                {
                    "candidate": candidate,
                    "metric": metric,
                    "value": value,
                    "label_y": value + offset,
                    "label": label,
                    "signal": signal,
                }
            )
    frame = pd.DataFrame(rows)
    frame["candidate"] = pd.Categorical(
        frame["candidate"], categories=["o1", "o4", "o2", "o3"], ordered=True
    )
    frame["metric"] = pd.Categorical(
        frame["metric"],
        categories=["total reward r", "group advantage A"],
        ordered=True,
    )
    return frame


def write_reward_advantage_plot(path: Path, payload: dict[str, Any]) -> None:
    try:
        import matplotlib
        import pandas as pd

        matplotlib.use("pgf", force=True)

        from plotnine import (
            aes,
            element_blank,
            element_text,
            facet_wrap,
            geom_col,
            geom_hline,
            geom_text,
            ggplot,
            labs,
            scale_fill_manual,
            theme,
            theme_minimal,
        )
    except ImportError as exc:
        raise RuntimeError(
            "plotnine and pandas are required to generate Chapter 8 figures"
        ) from exc

    frame = reward_advantage_frame(pd, payload)
    plot = (
        ggplot(frame, aes(x="candidate", y="value", fill="signal"))
        + geom_hline(yintercept=0, color="#555555", size=0.35)
        + geom_col(width=0.62)
        + geom_text(aes(y="label_y", label="label"), size=9, show_legend=False)
        + facet_wrap("~metric", nrow=1)
        + scale_fill_manual(
            values={"reinforce": "#2F7D59", "suppress": "#9B4D54"},
            labels=["reinforce", "suppress"],
        )
        + labs(
            x="candidate completion",
            y="chapter toy value",
            fill="update sign",
        )
        + theme_minimal(base_size=11)
        + theme(
            figure_size=(4.8, 2.2),
            panel_grid_major_x=element_blank(),
            panel_grid_minor=element_blank(),
            legend_position="bottom",
            strip_text=element_text(weight="bold"),
            axis_text_x=element_text(size=9),
        )
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    plot.save(str(path), width=4.8, height=2.2, units="in", verbose=False)
    pgf_source = path.read_text(encoding="utf-8")
    path.write_text(
        "\n".join(line.rstrip() for line in pgf_source.splitlines()) + "\n",
        encoding="utf-8",
    )


def write_figures(figures_dir: Path, payload: dict[str, Any]) -> None:
    write_reward_advantage_plot(
        figures_dir / "r1-zero-toy-reward-advantage.pgf", payload
    )


def print_summary(payload: dict[str, Any]) -> None:
    stats = payload["toy_reward_stats"]
    pass_record = payload["pass_at_one"]
    print(f"record_id={payload['record_id']}")
    print(f"mean={stats['mean']} population_std={stats['population_std']}")
    print(f"advantages={stats['advantages']}")
    print(f"pass_at_one={pass_record['pass_at_one']}")
    print("unit_test_shortcut=visible_reward_1_hidden_acceptance_0")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--figures-dir", type=Path)
    args = parser.parse_args(argv)
    command = (
        "python3 -B -m experiments.r1_rl_verl_practitioner."
        "toy_reward_and_grpo --output-dir "
        "experiments/r1_rl_verl_practitioner/results --figures-dir "
        "book/chapter_r1_zero_pure_rl_reasoning/figures"
    )
    payload = build_payload(command)
    if args.output_dir is not None:
        write_outputs(args.output_dir, payload)
    if args.figures_dir is not None:
        write_figures(args.figures_dir, payload)
    print_summary(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
