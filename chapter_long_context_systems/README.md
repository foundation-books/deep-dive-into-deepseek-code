# Long-Context Workload-Record Lab

This dependency-free companion turns the chapter's AtlasLedger task into
deterministic workload records. It validates evidence/distractor placement,
separates retrieval from synthesis, aggregates matched position buckets,
accounts for reused versus newly prefetched prompt positions, checks one cache
admission decision, and evaluates both sides of a mixed-workload fairness rule.

The fixture does not run a model or serving runtime. Its position scores,
latency values, admission projection, and reuse counts are declared teaching
records, not measurements or evidence for a context limit.

## Files

- `long_context_record_starter.py`: exercise scaffold.
- `long_context_record_reference.py`: workload, grading, reuse, and fairness reference.
- `long_context_record_solution.py`: runnable solution paired with the starter.
- `long_context_record_checkpoint.py`: compact JSON report.
- `fixtures/long_context_record_case.json`: fixed AtlasLedger records.
- `test_long_context_record_reference.py`: placement, grading, and rejection checks.

## Run

```sh
python3 long_context_record_checkpoint.py
python3 test_long_context_record_reference.py
```
