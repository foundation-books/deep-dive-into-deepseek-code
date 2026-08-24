# Ordered Tool-Result Checkpoint

This standard-library checkpoint reproduces the repair trace beside the
ordered tool-result commitment invariant. Two parallel-safe reads finish in
reverse order, but the ledger releases them in assistant call order before an
exclusive edit can appear. Separate traces record an applied edit, denied
approval, and unavailable confinement.

The program is an authored scheduling ledger. It does not import or execute
DeepSeek Harness, invoke a model or tool, reproduce concurrency, or measure
runtime performance.

## Files

- `ordered_tool_results_checkpoint.py`: the compact ledger printed in the
  reader-facing checkpoint box.
- `test_ordered_tool_results_checkpoint.py`: forward-order, reverse-order,
  malformed-completion, denial, and unavailable-sandbox checks.

## Run

```sh
python3 ordered_tool_results_checkpoint.py
python3 test_ordered_tool_results_checkpoint.py
```
