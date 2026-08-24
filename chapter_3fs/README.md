# 3FS Version, Retry, and USRBIO-State Lab

This dependency-free lab keeps three 3FS version domains separate, classifies
stale table/chain/chunk requests, recognizes a same-operation retry, and checks
that a USRBIO buffer is not reused or deregistered before completion.

The state model is a source-grounded teaching oracle. It does not run 3FS,
model consensus or replication, perform RDMA, reproduce USRBIO, or establish
storage correctness or performance on a deployment.

## Files

- `threefs_state_starter.py`: reader scaffold for version and buffer states.
- `threefs_state_reference.py`: validated update/retry/ownership reference.
- `threefs_state_solution.py`: runnable solution paired with the starter.
- `threefs_state_checkpoint.py`: deterministic fixture report.
- `fixtures/threefs_state_case.json`: version and USRBIO transition cases.
- `test_threefs_state_reference.py`: stale-state, retry, and buffer checks.

## Run

```sh
python3 threefs_state_checkpoint.py
python3 test_threefs_state_reference.py
```
