# Inference Cost and Cache Accounting Lab

This dependency-free lab makes the chapter's shape-level accounting
executable. It computes dense KV-cache bytes, simplified latent-cache bytes,
square and causal-prefill score terms, decode score terms, and the V3
materialized-versus-absorbed cache-width ratio.

The outputs are dimensional and storage records. They are not latency,
throughput, device-capacity, or production-serving measurements. The V3 values
follow the configuration and inference-model revisions recorded in the book's
source basis.

## Files

- `inference_cost_starter.py`: exercise scaffold.
- `inference_cost_reference.py`: reusable formulas and validation.
- `inference_cost_solution.py`: runnable solution paired with the starter.
- `inference_cost_checkpoint.py`: compact executable report.
- `kv_cache_ledger_checkpoint.py`: printed toy MHA/MQA/latent byte ledger.
- `fixtures/v3_cache_case.json`: deterministic V3 and toy inputs.
- `test_inference_cost_reference.py`: formula and rejection checks.

## Run

From this directory:

```sh
python3 inference_cost_checkpoint.py
python3 kv_cache_ledger_checkpoint.py
python3 test_inference_cost_reference.py
```

From `code/`, run every chapter-local check with:

```sh
make chapter-code-checks
```
