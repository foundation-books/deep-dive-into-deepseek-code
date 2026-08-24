# R1-Zero Group-Relative Advantage Checkpoint

This CPU-only checkpoint executes the population-standard-deviation teaching
convention used by the R1-Zero chapter. It is a compact arithmetic fixture, not
a reconstruction of DeepSeek's private trainer.

## Files

- `grpo_advantage_starter.py`: group-normalization exercise scaffold.
- `grpo_advantage_checkpoint.py`: compact validated arithmetic reference.
- `grpo_advantage_solution.py`: runnable solution paired with the starter.
- `test_grpo_advantage_checkpoint.py`: ordinary and edge-case checks.
- `toy_reward_and_grpo.py`: deterministic reward, format-ablation, pass@1,
  and group-advantage records used by the chapter's worked example.

Run it and its edge-case check from this directory:

```sh
python3 grpo_advantage_checkpoint.py
python3 test_grpo_advantage_checkpoint.py
python3 toy_reward_and_grpo.py
```
