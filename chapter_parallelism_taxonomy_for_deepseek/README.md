# Parallelism Ownership and Collective-Ledger Lab

This dependency-free lab builds rank coordinates for explicitly independent
axes, validates overlapping communication groups, computes shard ownership,
and records collective input/output buffer volumes. It deliberately does not
multiply every named parallel degree: expert or sequence groups may overlap
the DP/TP/PP coordinate plan.

The byte ledger is algorithm-independent buffer accounting, not measured wire
traffic, latency, overlap, or a reconstruction of DeepSeek-V3's production
topology.

## Files

- `parallelism_plan_starter.py`: reader scaffold for coordinates and volumes.
- `parallelism_plan_reference.py`: validated ownership-plan reference.
- `parallelism_plan_solution.py`: runnable solution paired with the starter.
- `parallelism_plan_checkpoint.py`: deterministic fixture report.
- `fixtures/parallelism_plan_case.json`: eight-rank teaching topology.
- `test_parallelism_plan_reference.py`: overlap, divisibility, and group checks.

## Run

```sh
python3 parallelism_plan_checkpoint.py
python3 test_parallelism_plan_reference.py
```
