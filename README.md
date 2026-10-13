# Deep Dive into DeepSeek Companion Code

This tree is the public-facing companion code for Deep Dive into DeepSeek. It
is educational sample code, not an installable Python package. The
`pyproject.toml` file defines a small reader environment for local checks and
chapter exercises.

<p>
  <img src="assets/deep-dive-into-deepseek-volume-1-cover.jpg" alt="Deep Dive into DeepSeek Volume I front cover" width="220">
  <img src="assets/deep-dive-into-deepseek-volume-2-cover.jpg" alt="Deep Dive into DeepSeek Volume II front cover" width="220">
</p>

## Book Information

| Field | Details |
| --- | --- |
| Full title | Deep Dive into DeepSeek |
| Edition | First Edition |
| Author | Yin Yang |
| Publication status | Ebook, paperback, and hardcover editions available on Amazon |
| Language | English |
| Publisher | Foundation Books Project |
| Series | Foundation Books |
| Book homepage | [Sample chapters, overview slides, and edition links](https://foundation-books.github.io/deep-dive-into-deepseek/) |
| Volume I | Models, Training, and Reasoning |
| Volume I paperback ASIN | [B0HG7YQF7J](https://www.amazon.com/dp/B0HG7YQF7J) |
| Volume I hardcover ASIN | [B0HGBDJZGN](https://www.amazon.com/dp/B0HGBDJZGN) |
| Volume I ebook ASIN | [B0HHJT5BFB](https://www.amazon.com/dp/B0HHJT5BFB) |
| Volume II | Systems, Kernels, and Integration |
| Volume II paperback ASIN | [B0HG84KZBD](https://www.amazon.com/dp/B0HG84KZBD) |
| Volume II hardcover ASIN | [B0HGBFM4RG](https://www.amazon.com/dp/B0HGBFM4RG) |
| Volume II ebook ASIN | [B0HHJWLFG4](https://www.amazon.com/dp/B0HHJWLFG4) |

The book calls this directory the *companion code root*. Paths printed in
the book are relative to this directory.

## Publication Boundary

This companion is the current reader-facing code release. It does not include
the book source, source-basis metadata, raw author experiment archives, cluster
logs, or book-production files. Files under `experiments/` are selected public
harnesses, fixtures, and reviewed summaries rather than a mirror of the
author's full evidence archive.

## Setup

Use Python 3.10, 3.11, or 3.12. The dependency-light checks can run with a
system Python:

```sh
make smoke-checks
```

If you prefer an isolated environment, install the Poetry project first:

```sh
poetry install
poetry run make smoke-checks
```

## Checks

Run checks from `code/`:

```sh
make smoke-checks
```

The smoke checks parse maintained Python files, run lightweight readability
rules, validate the 37-entry chapter coverage contract, validate release
hygiene and the released experiment manifest, and run chapter-local
`test_*.py` files. In the source repository they also verify that each recorded
reader link resolves to a real manuscript section that names the companion
path, and they execute every runnable manifest command. A standalone companion
checkout cannot perform the manuscript-link half of that check because it does
not include the book source. The checks do not launch model servers, import heavyweight
hardware packages, or run Ruff, mypy, or Vulture.

Maintainers working in the textbook source repository can run the complete,
pinned Python quality gate from `code/`:

```sh
make full-quality-checks
```

This target delegates to the canonical root maintenance tooling, which runs
Ruff formatting and linting, mypy, Vulture, and the readability policy. It is
not available in a standalone companion-code checkout; use `smoke-checks`
there.

The readability gate limits production modules/functions/branch points/nested
definitions to 500/80/15/4; test code uses 600/100/16/16. Existing exceptions
are no-growth ratchets in `scripts/python-readability-baseline.json`: when debt
shrinks, the recorded limit must shrink with it.

Use the narrower structure checks when you only want release and syntax hygiene:

```sh
make structure-checks
```

When a task is deliberately ignoring experiment harnesses, use:

```sh
make non-experiment-python-check
```

## Companion Coverage

`chapter_coverage.json` is the complete machine-checked coverage contract. It
classifies every numbered chapter and appendix as a direct companion, shared
companion, intentional no-code surface, or explicit planned gap. Run
`make chapter-coverage-check` after changing chapter order, paths, commands, or
companion inventory.

| Book topic | Companion path | Check |
| --- | --- | --- |
| Orientation three-logit decoding | `chapter_preliminaries_for_the_deepseek_book/` | `make chapter-code-checks` |
| Inference cost and cache accounting | `chapter_inference_cost_model/` | `make chapter-code-checks` |
| DeepSeekMoE routing capacity | `chapter_deepseekmoe_sparse_computation/` | `make chapter-code-checks` |
| Multi-Head Latent Attention cache accounting | `chapter_multi_head_latent_attention/` | `make chapter-code-checks` |
| DeepSeek-V3 shape ledger | `chapter_deepseek_v3_architecture/` | `make chapter-code-checks` |
| DeepSeek-V3 pretraining state ledger | `chapter_deepseek_v3_pretraining/` | `make chapter-code-checks` |
| DeepSeek-V3 packed SFT and sparse customization | `chapter_deepseek_v3_post_training/` | `make chapter-code-checks` |
| R1-Zero group-relative advantage | `chapter_r1_zero_pure_rl_reasoning/` | `make chapter-code-checks` |
| DeepSeek-R1 mini veRL lab | `chapter_deepseek_r1/` | `make chapter-code-checks` |
| Math exact answers and proof records | `chapter_deepseek_math_and_prover/` | `make chapter-code-checks` |
| V3.2 sparse-attention selection | `chapter_deepseek_v3_2_sparse_long_context/` | `make chapter-code-checks` |
| V4 architecture Sinkhorn and shared runtime records | `chapter_deepseek_v4/` | `make chapter-code-checks` |
| V4 Training rectangular Muon trace | `chapter_deepseek_v4_training/` | `make chapter-code-checks` |
| V4 agent ordered tool-result ledger | `chapter_deepseek_v4_agent_interfaces_and_execution/` | `make chapter-code-checks` |
| Engram lookup, collision, and gating | `chapter_engram_conditional_memory/` | `make chapter-code-checks` |
| Coder fixture-only patch checking | `chapter_deepseek_coder/` | `make chapter-code-checks` |
| Multimodal processor records | `chapter_multimodal_deepseek_vl_and_janus/` | `make chapter-code-checks` |
| OCR view and compression accounting | `chapter_deepseek_ocr_document_compression/` | `make chapter-code-checks` |
| Systems execution and ownership state | `chapter_systems_foundations/` | `make chapter-code-checks` |
| Serving prefill/decode scheduling | `chapter_serving_deepseek_models/` | `make chapter-code-checks` |
| FlashMLA split-KV combination | `chapter_flashmla/` | `make chapter-code-checks` |
| DeepGEMM numerical oracle | `chapter_deepgemm/` | `make chapter-code-checks` |
| TileKernels MoE route maps | `chapter_tilekernels_tilelang_kernel_surfaces/` | `make chapter-code-checks` |
| Parallelism ownership and collective ledgers | `chapter_parallelism_taxonomy_for_deepseek/` | `make chapter-code-checks` |
| DeepEP dispatch/combine semantics | `chapter_deepep/` | `make chapter-code-checks` |
| Mega MoE output and lifecycle invariants | `chapter_mega_moe/` | `make chapter-code-checks` |
| EPLB placement | `chapter_eplb/` | `make chapter-code-checks` |
| DualPipe schedule checking | `chapter_dualpipe/` | `make chapter-code-checks` |
| 3FS version, retry, and USRBIO state | `chapter_3fs/` | `make chapter-code-checks` |
| smallpond shuffle and first-success publication | `chapter_smallpond/` | `make chapter-code-checks` |
| Format-aware FP8/FP4 records | `chapter_precision_quantization_numerical_correctness/` | `make chapter-code-checks` |
| Long-context workload records | `chapter_long_context_systems/` | `make chapter-code-checks` |
| System correctness and replay | `chapter_correctness_testing_for_deepseek_systems/` | `make chapter-code-checks` |
| Evaluation boxed-answer extraction | `chapter_evaluation_methodology/` | `make chapter-code-checks` |
| Expert NVIDIA developer evidence capture | `chapter_expert_nvidia_developer_track/` | `make expert-nvidia-static-check` |

## Optional Notebook Labs

The current release includes no notebooks. The optional dependency group is
reserved for future output-free notebook labs.

Notebook dependencies are optional:

```sh
poetry install --with notebooks
```

Notebook files should stay output-free in Git. Before committing notebook edits,
restart the kernel, clear outputs, and from `code/` run `make notebook-check`.

## Optional Experiment Harnesses

The generated public files are declared in
`../scripts/public-source-mirrors.json`. This one ownership map covers the
shared readability checker and policy under `code/scripts/` as well as public
experiment sources and fixtures. Comment-capable generated files carry a
header naming their canonical source; strict JSON, JSONL, and other data formats
remain byte-identical. The manifest also records nondefault executable modes so
recreated command-line tools keep their public permissions. Refresh the
generated mirrors with:

```sh
make sync-public-mirrors
```

The release audit rejects generated-mirror drift and undeclared experiment
counterparts. The harness manifest and two public/private README splits are
listed as approved projections in the same ownership map. Their structural
validators record the intentional omissions, and the sync command never
overwrites them.

The static harness check validates manifest-listed files and shared helper
contracts. Hardware-specific runs should keep raw output under ignored
`experiments/**/runs/` directories. Reviewed aggregate result summaries may be
committed when they are cited by the book.

## Experiment Coverage

| Area | Companion path |
| --- | --- |
| Volume I DeepSeek result ledger | `experiments/volume_i_thor/` |
| Systems repo walkthrough contracts | `experiments/system_repo_walkthroughs/` |
| Volume II Panther cluster-harness map | `experiments/volume_ii_panther/` |

## Data And Artifacts

Keep secrets, downloaded datasets, generated outputs, local traces, model
weights, raw experiment runs, private device configs, and experiment-tracker
directories out of the public tree. Reviewed aggregate result summaries may be
committed when they are part of the book evidence record.
