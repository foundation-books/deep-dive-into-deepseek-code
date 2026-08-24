# R1 RL and veRL Practitioner Harnesses

This directory contains small, deterministic practitioner artifacts for the
R1-Zero and R1 chapters. They are teaching records, not reproductions of
DeepSeek's private R1-Zero or R1 training runs.

- `toy_reward_and_grpo.py` generates the R1-Zero toy reward table, format
  ablation, unit-test reward example, pass@1 calculation, and optional
  plotnine figure.
- `mini_r1_prompts.jsonl` is a tiny prompt fixture for the DeepSeek-R1 mini lab.
- `mini_r1_reward.py` is a framework-neutral reward adapter for the running
  pair prompt.

Validate the reward adapter, including its zero-reward parse-failure policy:

```bash
python3 -B -m experiments.r1_rl_verl_practitioner.mini_r1_reward --self-test
```
- `mini_r1_verl_record.example.json` records the data, reward, command
  template, rollout backend choice, checkpoint path, and observability fields a
  veRL GRPO job would need before it can be treated as rerunnable evidence.

Run the deterministic R1-Zero harness from the repository root:

```bash
python3 -B -m experiments.r1_rl_verl_practitioner.toy_reward_and_grpo \
  --output-dir experiments/r1_rl_verl_practitioner/results \
  --figures-dir book/chapter_r1_zero_pure_rl_reasoning/figures
```

The veRL record is an execution contract. It must be checked against the pinned
veRL and `verl-recipe` revisions recorded in `book/_metadata/source_basis.json`
before anyone treats the command template as a completed experiment.
