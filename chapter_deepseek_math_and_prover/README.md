# Exact-Answer and Proof-Record Lab

This dependency-free companion keeps an informal final-answer scorer separate
from a formal proof-check record. It classifies one boxed integer as accepted,
incorrect, or unparseable, and accepts a proof record only when the checker
completed successfully with no errors, timeouts, `sorry`, or unfinished goals.

`fixtures/percentage_difference.lean` is optional: readers with Lean 4 and
Mathlib installed can ask the checkpoint to run it. The Python tests validate
the protocol without requiring Lean. A passing Lean file proves its formal
statement under that environment; it does not certify that the statement is a
faithful translation of the English problem.

## Files

- `math_prover_starter.py`: exercise scaffold.
- `math_prover_reference.py`: exact-answer and proof-record reference.
- `math_prover_solution.py`: runnable solution paired with the starter.
- `math_prover_checkpoint.py`: compact status trace printed in Section 10.4,
  with optional Lean execution.
- `fixtures/math_prover_case.json`: fixed answer and checker records.
- `fixtures/percentage_difference.lean`: optional formal theorem fixture.
- `test_math_prover_reference.py`: parser, protocol, and rejection checks.

## Run

```sh
python3 math_prover_checkpoint.py
python3 test_math_prover_reference.py
python3 math_prover_checkpoint.py --verify-lean
```
