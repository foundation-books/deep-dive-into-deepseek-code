# Systems Execution-State Lab

This dependency-free lab turns the chapter's reusable ordering vocabulary into
a small state machine. One owner issues asynchronous work, commits it, records
completion, waits, publishes the result, and transfers ownership. Invalid
ordering and stale-owner actions fail closed.

The state machine is a teaching contract. It is not a CUDA simulator, memory
model, graph runtime, distributed protocol, or performance measurement.

## Files

- `execution_state_starter.py`: reader scaffold for transition validation.
- `execution_state_reference.py`: issue/commit/wait/publication reference.
- `execution_state_solution.py`: runnable solution paired with the starter.
- `execution_state_checkpoint.py`: deterministic transition report.
- `fixtures/execution_state_case.json`: one complete producer/consumer trace.
- `test_execution_state_reference.py`: ordering, ownership, and rejection checks.

## Run

```sh
python3 execution_state_checkpoint.py
python3 test_execution_state_reference.py
```
