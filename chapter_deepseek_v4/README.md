# V4 Architecture and Integration Labs

This dependency-free companion executes the architecture chapter's exact
two-alternation Sinkhorn trace and validates three runtime boundaries: request
and visible cache-accounting records, the five-part heterogeneous serving-cache
inventory, and greedy speculative draft/verify/commit state.

The fixture is a mathematical integration record. It does not load V4 weights,
run CSA or HCA, reproduce a production cache layout, preserve a stochastic
target distribution, or establish speculative-decoding speedup.

## Files

- `v4_integration_starter.py`: exercise scaffold.
- `v4_integration_reference.py`: validated record and commit reference.
- `v4_integration_solution.py`: runnable solution paired with the starter.
- `v4_integration_checkpoint.py`: compact JSON report.
- `v4_sinkhorn_checkpoint.py`: printed exact-rational Sinkhorn trace.
- `fixtures/v4_integration_case.json`: fixed CaseBridge and draft trace.
- `test_v4_integration_reference.py`: accounting and state-rejection checks.
- `test_v4_sinkhorn_checkpoint.py`: exact matrix and normalization checks.

## Run

```sh
python3 v4_integration_checkpoint.py
python3 test_v4_integration_reference.py
python3 v4_sinkhorn_checkpoint.py
python3 test_v4_sinkhorn_checkpoint.py
```
