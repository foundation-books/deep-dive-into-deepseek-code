# Multi-Head Latent Attention Cache Accounting

This lab is a small, CPU-only exercise for the MLA cache-footprint idea. It
compares a standard per-token KV cache shard with a simplified MLA cache that
stores one latent vector plus the positional key component per token. A second
printed checkpoint executes the chapter's one-pair NoPE/RoPE score split.

Run from this directory:

```sh
python3 test_mla_cache_accounting.py
```

Or run all chapter checks from `code/`:

```sh
make chapter-code-checks
```

Fill the TODOs in `mla_cache_accounting_starter.py`, then compare against
`mla_cache_accounting_solution.py`.

`mla_v3_cache_checkpoint.py` is the compact source-grounded byte ledger printed
in the chapter; the same test file checks its scalar and BF16 byte counts.
`nope_rope_score_checkpoint.py` is the printed two-offset score trace. It
preserves the non-RoPE term while rotating one key pair; it is not a complete
MLA projection or production RoPE layout.
