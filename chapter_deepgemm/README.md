# GEMM and Block-Scale Numerical Oracle

This dependency-free companion implements the chapter's mathematical
`D = C + A B^T` reference, a format-neutral block-scale reconstruction, and a
declared absolute/relative tolerance check. The fixture deliberately keeps the
quantized payload and its scale layout separate before accumulation.

The companion does not encode real FP8, FP4, or NVFP4 bit patterns, reproduce
DeepGEMM layouts, select a JIT plan, launch a GPU kernel, or make a performance
claim. Exact DeepGEMM paths and revisions remain in the book's source basis.
The book's implementation lenses quote DeepGEMM revision
`1f6f3f378920ccb5cc036ef43eb3f5972e921713`, including
`deep_gemm/include/deep_gemm/ptx/tma.cuh`,
`deep_gemm/include/deep_gemm/ptx/wgmma.cuh`, and
`csrc/jit_kernels/impls/sm90_bf16_gemm.hpp`, under the MIT License.

The retained SM90 FP8 generated-instantiation excerpt comes from the earlier
H200 measurement pin `54e22612409371d6364144b69086735beb54e98b`. Its public
packet at
`experiments/precision_profiler_packet/results/panther_h200_expanded_precision_profiler_2026_07_20.json`
records the artifact coordinate
`cache/kernel.sm90_fp8_gemm_1d2d.5bd70ceb4c7202ef1d077eb0d1777886/kernel.cu`
and SHA-256
`e3f729f4042e30a1429ae3a4254a8463b8727888d71e92ac0c5d879633b5aec5`.

## Files

- `gemm_quant_starter.py`: exercise scaffold.
- `gemm_quant_reference.py`: reconstruction, GEMM, and tolerance reference.
- `gemm_quant_solution.py`: runnable solution paired with the starter.
- `gemm_quant_checkpoint.py`: compact JSON report.
- `fixtures/quantized_gemm_case.json`: fixed payload, scales, and additive C.
- `test_gemm_quant_reference.py`: numerical and validation checks.

## Run

```sh
python3 gemm_quant_checkpoint.py
python3 test_gemm_quant_reference.py
```
