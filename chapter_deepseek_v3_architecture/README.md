# DeepSeek-V3 Shape Ledger

This dependency-free companion validates a small V3 configuration record and
derives the chapter's architecture-facing shape ledger: residual width, dense
and MoE layer counts, materialized and absorbed cache widths, routed-expert
applications, and the separate MTP layer-id boundary. The printed parameter
checkpoint separately reconstructs the stored, mechanically active, and
world-size-16 logical ownership totals.

It does not load checkpoints, execute the model, reconstruct private training,
or prove that a serving runtime uses MTP. Values follow the V3 configuration,
inference model, and weight-layout revisions recorded in the book's source
basis.

## Files

- `v3_shape_ledger_starter.py`: alias-resolution exercise scaffold.
- `v3_shape_ledger_reference.py`: validated ledger implementation.
- `v3_shape_ledger_solution.py`: runnable solution paired with the starter.
- `v3_shape_ledger_checkpoint.py`: compact JSON report.
- `v3_parameter_ledger_checkpoint.py`: printed component and parameter ledgers.
- `fixtures/v3_shape_config.json`: deterministic dual-alias configuration.
- `test_v3_shape_ledger.py`: derived-value and rejection checks.

## Run

```sh
python3 v3_shape_ledger_checkpoint.py
python3 v3_parameter_ledger_checkpoint.py
python3 test_v3_shape_ledger.py
```
