# V3 Pretraining State-Ledger Lab

This dependency-free companion turns the chapter's toy MoE pretraining state
into an executable ledger. It checks route-count conservation, separates
stored parameters from per-token active work, computes parameter, gradient,
optimizer, activation, communication, and temporary bytes, and audits the
fields needed for a recoverable checkpoint.

The values are the chapter's declared toy inputs. They do not reconstruct
DeepSeek-V3's private optimizer, sharding, checkpoint format, allocator peak,
training throughput, or production recovery history.

## Files

- `training_state_ledger_starter.py`: exercise scaffold.
- `training_state_ledger_reference.py`: validated accounting reference.
- `training_state_ledger_solution.py`: runnable solution paired with the starter.
- `training_state_ledger_checkpoint.py`: compact invariant trace printed in
  Section 6.4.
- `fixtures/training_state_case.json`: fixed twelve-token MoE case.
- `test_training_state_ledger.py`: positive and rejection checks.

## Run

```sh
python3 training_state_ledger_checkpoint.py
python3 test_training_state_ledger.py
```
