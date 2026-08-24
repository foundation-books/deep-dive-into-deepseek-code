<!-- @generated via scripts/public-source-mirrors.json; do not edit directly.
Canonical source: experiments/system_repo_walkthroughs/README.md -->
# System Repo Walkthrough Fixtures

This directory adds the first companion-code layer for the systems chapters:
Serving, FlashMLA, DeepGEMM, DeepEP, EPLB/LPLB, DualPipe, and 3FS.

The fixtures are intentionally dependency-free. They do not import the upstream
repos, CUDA, PyTorch, SGLang, vLLM, or Transformers. They give readers concrete
records to inspect before they run heavyweight kernels or distributed jobs.

## What This Covers

- `source_surface_manifest.example.json` lists the upstream files and symbols a
  repo-focused reader should open for the systems chapters.
- `system_repo_contracts.example.json` records small deterministic contracts for
  serving traces, FlashMLA layouts, DeepGEMM tolerance records, DeepEP
  dispatch/combine replay, EPLB placement maps, DualPipe schedule fields, and
  the 3FS USRBIO call sequence.
- `system_repo_walkthroughs.py validate` can check a local source mirror for
  those files and symbols without importing the projects.

## Regenerate Fixtures

Run from `code/`:

```bash
python3 -B -m experiments.system_repo_walkthroughs.system_repo_walkthroughs \
  build --output-dir experiments/system_repo_walkthroughs
```

Run the dependency-free self-test:

```bash
python3 -B -m experiments.system_repo_walkthroughs.system_repo_walkthroughs self-test
```

## Optional Source Validation

If a local source mirror is available, pass it explicitly:

```bash
python3 -B -m experiments.system_repo_walkthroughs.system_repo_walkthroughs \
  validate --source-root <source-root> \
  --output experiments/system_repo_walkthroughs/runs/source_validation.local.json
```

You can also set `DEEPSEEK_SOURCE_ROOT` and omit `--source-root`.

The `runs/` path is ignored. Validation reports SGLang as optional because this
workspace may not include the runtime checkout even when the book records a
serving bridge audit.

## Source Boundary

These records are not benchmark results. They are executable reading aids and
fixture schemas. A performance claim still needs a hardware record, exact source
revision, command, logs, and correctness output before it can replace a pending
result marker in the book.
