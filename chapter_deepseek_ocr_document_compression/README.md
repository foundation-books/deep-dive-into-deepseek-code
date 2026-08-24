# DeepSeek-OCR Compression-Ledger Lab

This dependency-free lab separates three counts that the chapter keeps
distinct: encoder patch positions, paper-level decoder-facing visual features,
and runtime prompt replacement tokens. It validates local/global view geometry
and builds the dynamic-mode feature ledger for DeepSeek-OCR or OCR-2 fixtures.

The calculation is geometry and accounting only. It does not run either OCR
model, reproduce image transforms, score a document, or turn a runtime
placeholder count into a paper-level feature claim.

## Files

- `ocr_compression_starter.py`: reader scaffold for view and total accounting.
- `ocr_compression_reference.py`: validated geometry and counter reference.
- `ocr_compression_solution.py`: runnable solution paired with the starter.
- `ocr_compression_checkpoint.py`: compact geometry trace printed in
  Section 17.4.
- `fixtures/ocr_compression_case.json`: OCR-2 local/global view record.
- `test_ocr_compression_reference.py`: geometry, totals, and rejection checks.

## Run

```sh
python3 ocr_compression_checkpoint.py
python3 test_ocr_compression_reference.py
```
