# Canonical Multimodal-Record Lab

This dependency-free companion makes the chapter's eight-field record
executable. It validates one image-conditioned exact-count specialization and
one text-to-image specialization, derives a patch-position ledger, and keeps
input artifacts, processor bindings, model identity, branch, prompt, run
configuration, typed output, and scoring contract attached to the correct
task.

The lab starts from the canonical record contract in Section 17.1.

The fixture does not run DeepSeek-VL, VL2, Janus, Janus-Pro, or JanusFlow. Its
patch arithmetic is not a universal visual-token count, and its generation
record is metadata rather than a quality result.

## Files

- `multimodal_record_starter.py`: exercise scaffold.
- `multimodal_record_reference.py`: canonical record and geometry reference.
- `multimodal_record_solution.py`: runnable solution paired with the starter.
- `multimodal_record_checkpoint.py`: compact object-and-position trace used in
  the visual-understanding part.
- `fixtures/multimodal_record_case.json`: paired shelf-task records.
- `test_multimodal_record_reference.py`: object, hash, geometry, and scorer checks.

## Run

```sh
python3 multimodal_record_checkpoint.py
python3 test_multimodal_record_reference.py
```
