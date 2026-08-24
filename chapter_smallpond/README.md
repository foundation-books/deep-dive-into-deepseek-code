# smallpond Shuffle and Publication Reference

This dependency-free companion turns two smallpond correctness contracts into
executable records. It expands a destination partition into its required
producer outputs, selects only datasets attached by successful runtimes, and
keeps retry, scheduler-epoch, and speculative-attempt identities distinct until
the first successful runtime supplies the downstream dataset.

The reference is a source-grounded teaching oracle for the smallpond revision
recorded in the book's source basis. It does not run smallpond, Ray, DuckDB,
Arrow, Polars, or 3FS; reproduce GraySort; model resource enforcement; or make
arbitrary user side effects transactional.

## Files

- `smallpond_publication_starter.py`: shuffle and publication exercise scaffold.
- `smallpond_publication_reference.py`: validated dependency and attempt-state reference.
- `smallpond_publication_solution.py`: runnable solution paired with the starter.
- `smallpond_publication_checkpoint.py`: deterministic fixture report.
- `fixtures/smallpond_publication_case.json`: fixed shuffle, retry, and speculation trace.
- `test_smallpond_publication_reference.py`: completeness, identity, and rejection checks.

## Run

```sh
python3 smallpond_publication_checkpoint.py
python3 test_smallpond_publication_reference.py
```
