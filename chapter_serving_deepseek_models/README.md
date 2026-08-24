# Prefill and Decode Scheduling Simulator

This dependency-free simulator turns the serving chapter's two-request example
into a deterministic event trace. One request begins decode-ready while a
3,000-token prompt enters in 1,000-token chunks. The simulator records prefill
chunks, decode-token events, first-token ticks, completion ticks, and
inter-token tick gaps.

A tick is a logical scheduling position, not a millisecond. The simulator has
one abstract prefill lane and one abstract decode lane and therefore does not
model GPU contention, continuous-batching implementation details, queueing
distributions, cache allocation, throughput, or production latency.

## Files

- `serving_schedule_starter.py`: exercise scaffold.
- `serving_schedule_reference.py`: deterministic event simulator.
- `serving_schedule_solution.py`: runnable solution paired with the starter.
- `serving_schedule_checkpoint.py`: compact JSON trace.
- `fixtures/two_request_schedule.json`: fixed two-request input.
- `test_serving_schedule_reference.py`: trace and rejection checks.

## Run

```sh
python3 serving_schedule_checkpoint.py
python3 test_serving_schedule_reference.py
```
