# Strict Boxed-Answer Extraction Checkpoint

This dependency-light checkpoint implements the evaluation appendix's narrow
policy for accepting exactly one non-nested boxed integer. It is intentionally
not a general TeX parser.

## Files

- `strict_boxed_answer_starter.py`: parser-policy exercise scaffold.
- `strict_boxed_answer_checkpoint.py`: compact validated extraction reference.
- `strict_boxed_answer_solution.py`: runnable solution paired with the starter.
- `test_strict_boxed_answer_checkpoint.py`: edge-case checks.

Run it and its edge-case check from this directory:

```sh
python3 strict_boxed_answer_checkpoint.py
python3 test_strict_boxed_answer_checkpoint.py
```
