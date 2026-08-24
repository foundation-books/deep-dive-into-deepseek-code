# Safe Boolcfg Patch Lab

This dependency-free companion reconstructs the chapter's `boolcfg` task from
a structured, fixture-only replacement. It keeps applicability, allowed edit
scope, Python syntax, a deliberately tiny AST allowlist, and behavioral cases
as separate acceptance gates. Candidate source is never written to the reader's
working tree.

The restricted in-memory evaluator is suitable only for this authored teaching
fixture. It is not a general Python sandbox and must not be used to execute
untrusted model output; real generated patches require operating-system
isolation, no secrets, no network, fixed commands, and timeouts.

## Files

- `boolcfg_patch_starter.py`: exercise scaffold.
- `boolcfg_patch_reference.py`: scoped reconstruction and fixture checker.
- `boolcfg_patch_solution.py`: runnable solution paired with the starter.
- `boolcfg_patch_checkpoint.py`: compact authored-fixture trace printed in
  Section 15.6.
- `fixtures/boolcfg_patch_case.json`: base source, patch, and behavior cases.
- `test_boolcfg_patch_reference.py`: applicability, scope, safety, and behavior checks.

## Run

```sh
python3 boolcfg_patch_checkpoint.py
python3 test_boolcfg_patch_reference.py
```
