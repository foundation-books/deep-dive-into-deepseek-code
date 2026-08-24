# DeepSeek-R1 Mini veRL Lab

This chapter-owned companion directory contains a small prompt fixture, a
framework-neutral reward adapter, and a veRL execution-contract example. They
make the public mechanics concrete without claiming to reproduce DeepSeek's
private R1 training run.

## Files

- `mini_r1_prompts.jsonl`: one rule-verifiable prompt and its expected answer.
- `mini_r1_reward.py`: reward and parsing logic for the prompt.
- `mini_r1_reward_checkpoint.py`: three-case invariant trace printed in
  Section 9.7.
- `mini_r1_verl_record.example.json`: the data, rollout, reward, checkpoint,
  and observability fields needed before a veRL run can be called rerunnable.
- `test_mini_r1_reward.py`: dependency-light validation of all three artifacts.

Paths inside the execution-contract example are relative to the companion code
root. From `code/`, run:

```sh
python3 chapter_deepseek_r1/mini_r1_reward_checkpoint.py
python3 chapter_deepseek_r1/test_mini_r1_reward.py
```

The record is a dry-run contract. It is not evidence that the described
training job completed, and it does not disclose DeepSeek's prompt pool,
reward code, or cluster configuration.
