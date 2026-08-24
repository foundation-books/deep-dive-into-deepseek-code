# Correctness Oracle and Replay Reference

This dependency-free companion defines a small, reusable correctness record.
Each case binds a stable identity, component, inputs, expected output, required
metadata, observed metadata, and either an exact rule or a declared
absolute/relative tolerance. The evaluator reports numerical and metadata
verdicts separately and classifies failures as `none`, `metadata`,
`numerical`, or `both`.

The record checks only its declared abstraction. It does not prove that a CPU
model refines a CUDA/C++ implementation, validate an upstream repository, or
turn one passing fixture into production correctness evidence.

## Files

- `correctness_replay_starter.py`: exercise scaffold.
- `correctness_replay_reference.py`: canonical record, hashing, and evaluation.
- `correctness_replay_solution.py`: runnable solution paired with the starter.
- `correctness_replay_checkpoint.py`: compact JSON replay result.
- `fixtures/replay_case.json`: deterministic numerical replay case.
- `test_correctness_replay_reference.py`: exact, tolerant, metadata, and hash checks.

## Run

```sh
python3 correctness_replay_checkpoint.py
python3 test_correctness_replay_reference.py
```
