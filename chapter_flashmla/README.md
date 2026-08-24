# FlashMLA Split-KV Reference

This CPU-only companion makes the chapter's split-KV normalization invariant
executable. Each split supplies a normalized output vector and a natural-log
log-sum-exp value. The reference forms one stable global log-sum-exp and uses
it to rescale every partial output.

The companion is book-owned explanatory code, not a port or performance model
of the CUDA kernel. The book's FlashMLA implementation lens is excerpted from
FlashMLA revision `9241ae3ef9bac614dd25e45e507e089f888280e0`, path
`csrc/smxx/decode/combine/combine.cu`, which is distributed under the MIT
License. The upstream kernel performs its internal reduction in base 2; this
reference uses Python's natural-log `exp` and `log` while preserving the same
normalization identity.

## Files

- `split_kv_lse_starter.py`: stable-reduction exercise scaffold.
- `split_kv_lse_reference.py`: reusable stable reference implementation.
- `split_kv_lse_solution.py`: runnable solution paired with the starter.
- `split_kv_lse_checkpoint.py`: compact executable listing printed in the book.
- `test_split_kv_lse_reference.py`: dependency-light correctness checks.

## Run

```sh
python3 split_kv_lse_reference.py
python3 test_split_kv_lse_reference.py
```

From `code/`, run every chapter-local check with:

```sh
make chapter-code-checks
```
