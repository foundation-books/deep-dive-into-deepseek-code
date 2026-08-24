# DeepSeek-V3.2 Sparse-Selection Lab

This dependency-free lab makes the chapter's sparse-attention selection
boundary executable. For each causal query it selects a fixed top-k set from
declared indexer scores, constructs an exact local window, deduplicates their
union, and records dense-versus-sparse entry counts.

The scores are fixture data, not outputs from a V3.2 indexer. The lab does not
load model weights, implement the learned compression/indexer path, run
FlashMLA sparse kernels, measure latency, or establish retrieval quality.

## Files

- `sparse_attention_starter.py`: reader scaffold for selection and union logic.
- `sparse_attention_reference.py`: validated causal selection reference.
- `sparse_attention_solution.py`: runnable solution paired with the starter.
- `sparse_attention_checkpoint.py`: compact selection trace printed in
  Section 11.3.
- `fixtures/sparse_attention_case.json`: fixed score and window records.
- `test_sparse_attention_reference.py`: tie-break, causality, union, and rejection checks.

## Run

```sh
python3 sparse_attention_checkpoint.py
python3 test_sparse_attention_reference.py
```
