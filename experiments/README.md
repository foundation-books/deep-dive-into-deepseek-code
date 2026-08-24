<!-- @generated via scripts/public-source-mirrors.json; do not edit directly.
Canonical source: experiments/README.md -->
# Experiment Harnesses

This tree contains active DeepSeek experiment harness source, reviewed result
evidence, and ignored local run output.

In the textbook source repository, `layout.json` is the machine-readable
directory contract. Every maintained top-level campaign declares its role,
import mode, and reviewed-evidence boundary there; the root
`make experiment-layout-check` target validates it.

- Active source lives in the chapter or volume directories outside `runs/`.
- Reviewed, book-cited artifacts may be committed under selected `results/`
  directories.
- Raw run directories belong under `experiments/**/runs/`; they are ignored and
  should be excluded from broad audits, formatting, linting, and search unless a
  task is explicitly about historical run output.
- Shared remote inventory examples live at `experiments/devices.example.json`;
  copy that to ignored `experiments/devices.local.json` for local host details.
- `source_checkout` fields name the remote checkout or artifact root for the
  source being measured. DeepSeek work can span model repos, FlashMLA, DeepGEMM,
  DeepEP, EPLB, DualPipe, 3FS, and serving integrations.
- `system_repo_walkthroughs/` contains dependency-free fixtures for code-reading
  contracts before heavyweight kernel, runtime, or distributed experiments.
- Pinned direct dependencies for model-backed and plotting harnesses live in
  `environments/`; use the matching isolated environment instead of relying on
  whichever packages happen to be installed on a host.

## Invocation convention

Run maintained harnesses from the repository root as package modules:

```sh
python3 -B -m experiments.check_harnesses self-test
python3 -B -m experiments.<area>.<harness> --help
```

Package-mode execution gives every harness the same import root and avoids
making behavior depend on the caller's working directory. Direct file paths
remain a compatibility boundary for staged remote workers, but new local
commands, documentation, and checks should use `python -m`.

The repository `.rgignore` excludes `runs/`, `results/`, and Python bytecode
when auditing maintained experiment code. Use `rg --no-ignore` or an explicit
path when a task is about reviewed evidence under `results/`.
