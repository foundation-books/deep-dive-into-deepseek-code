# DeepSeek-V3 Post-Training Checkpoints

## Packed-SFT masks

`packed_sft_checkpoint.py` constructs the chapter's five-token packed-SFT
attention and loss masks. `packed_sft_printed_checkpoint.py` is the compact
listing printed in Section 7.3, and `test_packed_sft_checkpoint.py` checks the
mask, denominator, loss, leakage count, and invalid-input guards.

Run the printed trace and focused tests from the repository root:

```bash
python3 code/chapter_deepseek_v3_post_training/packed_sft_printed_checkpoint.py
python3 -m unittest discover \
  -s code/chapter_deepseek_v3_post_training \
  -p 'test_packed_sft_checkpoint.py'
```

## Sparse-customization accounting

This standard-library checkpoint reproduces the deterministic expert-selection
trace and parameter-unit ledger in Section 7.4. It is an accounting exercise,
not a training, quality, memory, or throughput benchmark.

## Files

- `sparse_customization_starter.py`: expert-selection and ledger scaffold.
- `sparse_customization_checkpoint.py`: validated accounting reference and
  full JSON report.
- `sparse_customization_printed_checkpoint.py`: compact invariant trace printed
  in Section 7.4.
- `sparse_customization_solution.py`: runnable solution paired with the starter.
- `test_sparse_customization_checkpoint.py`: focused selection and ledger checks.

Run the report from the repository root:

```bash
python3 code/chapter_deepseek_v3_post_training/sparse_customization_printed_checkpoint.py
```

Run the focused tests:

```bash
python3 -m unittest discover \
  -s code/chapter_deepseek_v3_post_training \
  -p 'test_sparse_customization_checkpoint.py'
```

The fixed trace selects seven routed experts across three layers. With the
chapter's abstract parameter units, routed-only ESFT updates and saves 14 units,
full SFT updates and saves 73 units, and LoRA/QLoRA update and save 8 adapter
units while retaining a frozen base. The router remains top-2, so it still
performs six routed-expert applications per token across the three layers.
