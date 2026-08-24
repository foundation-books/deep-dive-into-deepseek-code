# Three-Logit Decoding Checkpoint

This standard-library checkpoint evaluates the orientation chapter's softmax example for
logits `(2, 1, 0)` at temperature 1, checks that the probabilities sum to one,
and identifies the greedy token. It is arithmetic over an authored three-token
fixture, not a tokenizer or model inference run.

## Files

- `decoding_logits_checkpoint.py`: the compact program printed in Section 1.3.
- `test_decoding_logits_checkpoint.py`: baseline, perturbation, and rejection
  checks.

## Run

```sh
python3 decoding_logits_checkpoint.py
python3 test_decoding_logits_checkpoint.py
```
