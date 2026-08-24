# Engram Lookup and Collision Lab

This dependency-free lab makes the chapter's lookup boundary executable. It
forms a fixed-width canonical suffix, computes ordered multi-head table
addresses, retrieves fixture rows, reports address collisions, and applies a
hidden-state-dependent gate to the retrieved value.

The table rows and hash parameters are teaching fixtures. The lab does not
train an Engram layer, reproduce the paper's learned memory, model host-offload
latency, or establish benchmark quality.

The JSON-report path is a reduced collision diagnostic: it aggregates its
equal-width fixture rows and uses a compact hidden-state gate proxy. It is not
the manuscript's concatenate/project/gate equation. The two printed
checkpoints instead split the collision-aware trace in Section 14.3 into
multiplicative-XOR addressing and shared-value, branch-specific gating.

## Files

- `engram_lookup_starter.py`: reader scaffold for suffix, hash, and gate logic.
- `engram_lookup_reference.py`: validated lookup and collision reference.
- `engram_lookup_solution.py`: runnable solution paired with the starter.
- `engram_lookup_checkpoint.py`: deterministic fixture report.
- `engram_address_checkpoint.py`: printed multi-head address and collision trace.
- `engram_branch_gate_checkpoint.py`: printed shared-value and branch-gate trace.
- `fixtures/engram_lookup_case.json`: two suffixes with one intentional collision.
- `test_engram_lookup_reference.py`: padding, collision, gate, and rejection checks.

## Run

```sh
python3 engram_lookup_checkpoint.py
python3 engram_address_checkpoint.py
python3 engram_branch_gate_checkpoint.py
python3 test_engram_lookup_reference.py
```
