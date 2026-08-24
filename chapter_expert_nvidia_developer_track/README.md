# From Generated Source to Execution Evidence Companion

This directory is the runnable companion for the advanced Volume II
source-to-execution capstone. It provides one small CUDA/C++ teaching kernel and capture
protocols for DeepGEMM, FlashMLA, DeepEP, and TensorRT-LLM. It contains no
production-kernel result. The current reviewed teaching-kernel record is
`evidence/rtx5090_teaching_kernel_profile_2026_08_17.json`; the earlier
counter-blocked record remains at
`evidence/rtx5090_teaching_kernel_profile_2026_07_20.json`. A dry run, a source
listing, or an available profiler is not evidence that a workload selected a
path or achieved a performance result.

Raw builds, sanitizer logs, profiler reports, generated code, topology dumps,
and manifests belong under the ignored `build/` and `runs/` directories. Do not
commit them directly from a machine capture.

## Static check

The ordinary check needs Python 3.10 or newer, but no CUDA toolkit or GPU:

```sh
python3 test_expert_nvidia_developer_track.py
```

From the parent `code/` directory, the same check is available as:

```sh
make expert-nvidia-static-check
```

## Explicit-architecture build

CMake deliberately rejects implicit, `native`, `all`, and `all-major`
architecture selection. Pick the architecture of the GPU that will execute the
capture; do not copy this example without checking the device:

```sh
cmake -S . -B build \
  -DCMAKE_CUDA_ARCHITECTURES=90 \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build build --parallel
```

The executable uses deterministic float32 inputs, a double-accumulating CPU
oracle, CUDA error checks, naive and boundary-safe tiled kernels, and NVTX
ranges named `initialization`, `warmup`, `measurement`, and `validation`.
Correctness-only mode emits JSON with null timing fields:

```sh
./build/profiled_gemm \
  --m 129 --n 131 --k 127 --kernel both \
  --warmup 0 --iterations 1 --correctness-only
```

Without `--correctness-only`, the executable reports unprofiled CUDA-event
timing. Nsight timing remains diagnostic and is not substituted for it.

## Capture CLI

First inspect capability without creating evidence:

```sh
./scripts/capture_profile.sh doctor --json
./scripts/capture_profile.sh doctor --require cuda --require sanitizer
```

Resolve every command without running CUDA or creating a run directory:

```sh
./scripts/capture_profile.sh teaching \
  --run-dir runs/NV-Track-1-example \
  --cuda-arch 90 \
  --m 129 --n 131 --k 127 \
  --dry-run
```

On a compatible NVIDIA host, omit `--dry-run`. The default teaching sequence is
build, correctness, four Compute Sanitizer modes, unprofiled timing, Nsight
Compute, and Nsight Systems. Correctness and requested sanitizer stages gate
timing and profiling. The driver creates a new run directory and refuses to
overwrite an existing path:

```sh
./scripts/capture_profile.sh teaching \
  --run-dir runs/NV-Track-1-YYYYMMDD \
  --cuda-arch 90 \
  --m 129 --n 131 --k 127
```

The teaching-kernel Nsight Compute stage requests speed-of-light, launch,
occupancy, memory-workload, scheduler, warp-state, overview-roofline, and
single-precision hierarchical-roofline sections. Confirm those section names
with `ncu --list-sections` on the capture host before running a new tool
version. Component-plan captures retain the smaller base section set unless
their reviewed protocol explicitly expands it.

Exit status `0` means the requested raw capture completed, not that a claim was
reviewed. Status `2` means an invalid CLI, plan, or manifest; `3` means blocked
preflight; `5` means a command, required artifact, or finalization failed.

## Reviewed calibration record

The RTX 5090 record uses compute capability 12.0 and boundary shape
`129x131x127`. Both FP32 teaching kernels matched the CPU oracle with zero
maximum absolute and relative error. Memcheck, initcheck, racecheck, and
synccheck passed. Ordinary timing reported 0.00504320022 ms for the naive
kernel and 0.00343680009 ms for the tiled kernel; a native Nsight Systems report
retained one launch of each selected symbol and the NVTX ranges. A privileged
Nsight Compute follow-up retained both kernels with 18 replay passes apiece.
The 81-block launch on 170 SMs produced 0.08 waves per SM; achieved occupancy
was 15.078063% for the naive kernel and 16.637978% for the tiled kernel. The
reviewed JSON keeps those tiny-grid diagnostics distinct from a production
bottleneck or device-wide roofline claim. It also records that the original
harness manifest remained partial after its sudo wrapper failed, then composes
only the passed base stages and same-binary supplemental profiler reports.

The driver records exact argument arrays and never evaluates shell command
strings. It can write `blocked`, `failed`, or `captured` manifests. It cannot
write `reviewed`; review admission is a separate human decision.

## Component plans

Print a non-evidence template, fill every null or empty required field, and save
it outside the released source tree:

```sh
./scripts/capture_profile.sh print-plan --protocol deepgemm > /tmp/deepgemm-plan.json
./scripts/capture_profile.sh validate --manifest /tmp/deepgemm-plan.json
```

`print-plan` intentionally emits `record_kind: capture_plan_template`; change
that field to `capture_plan` only after completing the required semantic,
artifact, execution, measurement, and capture fields. Commands must be JSON
arrays, never shell strings. Then inspect the resolved wrappers:

```sh
./scripts/capture_profile.sh component \
  --protocol deepgemm \
  --plan /tmp/deepgemm-plan.json \
  --run-dir runs/deepgemm-example \
  --dry-run
```

The four cards in `evidence/lab-protocols.json` enforce these boundaries:

- DeepGEMM binds shape, dtype, layout, quantization, JIT state, selected
  symbol, generated artifacts, revision, oracle, and kernel filter.
- FlashMLA binds dense/sparse decode/prefill mode, full shape, causal and cache
  contracts, output/LSE oracle, extension hash, architecture path, and symbol.
- DeepEP binds every rank to GPU/NIC topology, route distribution, byte rule,
  runtime identity, all-rank evidence, and CUDA/NVTX/NCCL trace domains.
- TensorRT-LLM binds runtime and engine identities to one matched model,
  tokenizer, chat template, precision, parallelism, cache, arrival, warmup, and
  request contract; engine build/tuning stays outside serving measurements.

Each component plan that requests profiling must include a correctness stage
and a distinct unprofiled `timing` stage. A generic target returning zero is
not enough: the completed packet still needs the component-specific oracle and
selected-path artifacts before review.

## Packet layout and admission

A run directory contains `logs/`, `reports/`, an optional local `build/`, and
`evidence-manifest.json`. Report and log paths in the manifest are normalized
relative paths with SHA-256 hashes. Tool output arguments themselves use
absolute run-directory paths so an upstream target's working directory cannot
misplace a report.

The evidence states are deliberately separate:

1. `doctor`, `print-plan`, and `--dry-run` are capability or protocol records.
2. Correctness and sanitizer stages are executed gates.
3. `captured` means raw artifacts exist and passed structural validation.
4. Only an independently reviewed record may support a reader-facing claim.

The committed pending example contains workload semantics and required stages,
but no observed GPU, tool version, timing, throughput, or profiler value.
