# DeepEP Dispatch/Combine Semantic Reference

This CPU-only companion makes two DeepEP invariants executable:

1. dispatch emits one payload copy for each distinct token/destination-rank
   pair while retaining every expert route slot;
2. combine accepts every route contribution exactly once, applies its saved
   weight, and restores token-major order.

The companion is book-owned explanatory code, not a CUDA transport emulator or
performance model. The book's DeepEP implementation lens is excerpted from
DeepEP revision `60d44037a702f651a6e18bd4aea65ed8409051c2`, paths
`deep_ep/include/deep_ep/common/ptx.cuh` and
`deep_ep/include/deep_ep/impls/dispatch.cuh`, distributed under the MIT License.

## Files

- `dispatch_combine_starter.py`: dispatch/combine exercise scaffold.
- `dispatch_combine_reference.py`: reusable dispatch and combine semantics.
- `dispatch_combine_solution.py`: runnable solution paired with the starter.
- `dispatch_combine_checkpoint.py`: compact executable listing printed in the
  book.
- `test_dispatch_combine_reference.py`: dependency-light correctness and
  rejection checks.

## Run

```sh
python3 dispatch_combine_checkpoint.py
python3 dispatch_combine_reference.py
python3 test_dispatch_combine_reference.py
```

From `code/`, run every chapter-local check with:

```sh
make chapter-code-checks
```
