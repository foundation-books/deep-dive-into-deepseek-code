# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/system_repo_walkthroughs/system_repo_surfaces.py
"""Source-surface declarations for systems repository walkthroughs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourcePattern:
    path: str
    label: str
    pattern: str


@dataclass(frozen=True)
class RepoSurface:
    name: str
    printed_sections: str
    purpose: str
    required_files: tuple[str, ...]
    required_patterns: tuple[SourcePattern, ...]
    optional: bool = False


SOURCE_SURFACES: tuple[RepoSurface, ...] = (
    RepoSurface(
        name="FlashMLA",
        printed_sections="22.3-22.10",
        purpose="MLA decode/prefill source, metadata reuse, sparse FP8 layout.",
        required_files=(
            "FlashMLA/flash_mla/flash_mla_interface.py",
            "FlashMLA/tests/ref.py",
            "FlashMLA/tests/quant.py",
            "FlashMLA/tests/test_flash_mla_dense_decoding.py",
            "FlashMLA/tests/test_flash_mla_sparse_decoding.py",
            "FlashMLA/tests/test_flash_mla_sparse_prefill.py",
            "FlashMLA/benchmark/bench_flash_mla.py",
            "FlashMLA/csrc/api/dense_decode.h",
            "FlashMLA/csrc/api/sparse_decode.h",
        ),
        required_patterns=(
            SourcePattern(
                "FlashMLA/flash_mla/flash_mla_interface.py",
                "metadata factory",
                r"def\s+get_mla_metadata\s*\(",
            ),
            SourcePattern(
                "FlashMLA/flash_mla/flash_mla_interface.py",
                "decode entrypoint",
                r"def\s+flash_mla_with_kvcache\s*\(",
            ),
            SourcePattern(
                "FlashMLA/tests/ref.py",
                "sparse decode reference",
                r"def\s+ref_sparse_attn_decode\s*\(",
            ),
            SourcePattern(
                "FlashMLA/tests/quant.py",
                "FP8 cache quantizer",
                r"def\s+quantize_k_cache\s*\(",
            ),
        ),
    ),
    RepoSurface(
        name="DeepGEMM",
        printed_sections="23.6-23.9",
        purpose="JIT GEMM, grouped MoE GEMM, MegaGEMM, and tolerance records.",
        required_files=(
            "DeepGEMM/deep_gemm/__init__.py",
            "DeepGEMM/csrc/apis/gemm.hpp",
            "DeepGEMM/csrc/apis/layout.hpp",
            "DeepGEMM/csrc/apis/mega.hpp",
            "DeepGEMM/csrc/jit/compiler.hpp",
            "DeepGEMM/csrc/jit_kernels/impls/runtime_utils.hpp",
            "DeepGEMM/tests/test_bf16.py",
            "DeepGEMM/tests/test_fp8_fp4.py",
            "DeepGEMM/tests/test_mega_moe.py",
            "DeepGEMM/deep_gemm/testing/numeric.py",
        ),
        required_patterns=(
            SourcePattern(
                "DeepGEMM/deep_gemm/testing/numeric.py",
                "numeric diff helper",
                r"def\s+calc_diff\s*\(",
            ),
            SourcePattern(
                "DeepGEMM/tests/test_fp8_fp4.py",
                "M-grouped FP8/FP4 coverage",
                r"test_m_grouped_gemm_contiguous",
            ),
            SourcePattern(
                "DeepGEMM/tests/test_mega_moe.py",
                "Mega MoE fused path",
                r"(bf16_mega_moe|fp8_fp4_mega_moe)",
            ),
            SourcePattern(
                "DeepGEMM/csrc/jit_kernels/impls/runtime_utils.hpp",
                "compiled dimension helper",
                r"get_compiled_dim",
            ),
        ),
    ),
    RepoSurface(
        name="DeepEP",
        printed_sections="26.4, 26.6, 26.9, 26.10",
        purpose="Expert-parallel dispatch/combine buffers, events, and tests.",
        required_files=(
            "DeepEP/deep_ep/__init__.py",
            "DeepEP/deep_ep/buffers/elastic.py",
            "DeepEP/deep_ep/utils/event.py",
            "DeepEP/deep_ep/utils/refs.py",
            "DeepEP/deep_ep/utils/math.py",
            "DeepEP/deep_ep/utils/gate.py",
            "DeepEP/tests/elastic/test_ep.py",
            "DeepEP/csrc/elastic/buffer.hpp",
            "DeepEP/csrc/kernels/elastic/dispatch.hpp",
            "DeepEP/csrc/kernels/elastic/combine.hpp",
        ),
        required_patterns=(
            SourcePattern(
                "DeepEP/deep_ep/__init__.py",
                "ElasticBuffer export",
                r"ElasticBuffer",
            ),
            SourcePattern(
                "DeepEP/deep_ep/__init__.py",
                "EPHandle export",
                r"EPHandle",
            ),
            SourcePattern(
                "DeepEP/deep_ep/utils/event.py",
                "EventOverlap wrapper",
                r"class\s+EventOverlap",
            ),
            SourcePattern(
                "DeepEP/tests/elastic/test_ep.py",
                "elastic EP test dispatch call",
                r"\.dispatch\s*\(",
            ),
            SourcePattern(
                "DeepEP/tests/elastic/test_ep.py",
                "elastic EP test combine call",
                r"\.combine\s*\(",
            ),
        ),
    ),
    RepoSurface(
        name="EPLB",
        printed_sections="28.4-28.10",
        purpose="Static expert placement maps and dynamic LPLB redirection.",
        required_files=(
            "EPLB/eplb.py",
            "EPLB/README.md",
            "LPLB/lplb/eplb.py",
            "LPLB/lplb/planner.py",
            "LPLB/csrc/plugin.cpp",
            "LPLB/tests/test_solve.py",
            "LPLB/tests/test_idx_processing.py",
        ),
        required_patterns=(
            SourcePattern(
                "EPLB/eplb.py",
                "static rebalance entrypoint",
                r"def\s+rebalance_experts\s*\(",
            ),
            SourcePattern(
                "EPLB/eplb.py",
                "replication helper",
                r"def\s+replicate_experts\s*\(",
            ),
            SourcePattern(
                "LPLB/lplb/planner.py",
                "dynamic planner",
                r"class\s+Planner",
            ),
            SourcePattern(
                "LPLB/lplb/planner.py",
                "linear-problem solve",
                r"def\s+solve_probs\s*\(",
            ),
            SourcePattern(
                "LPLB/csrc/plugin.cpp",
                "runtime index mapper",
                r"map_idx",
            ),
        ),
    ),
    RepoSurface(
        name="DualPipe",
        printed_sections="29.5, 29.6, 29.10",
        purpose="Bidirectional pipeline schedule and communication overlap.",
        required_files=(
            "DualPipe/dualpipe/dualpipe.py",
            "DualPipe/dualpipe/dualpipev.py",
            "DualPipe/dualpipe/comm.py",
            "DualPipe/dualpipe/utils.py",
            "DualPipe/examples/example_dualpipe.py",
        ),
        required_patterns=(
            SourcePattern(
                "DualPipe/dualpipe/dualpipe.py",
                "DualPipe class",
                r"class\s+DualPipe",
            ),
            SourcePattern(
                "DualPipe/dualpipe/dualpipe.py",
                "training step",
                r"def\s+step\s*\(",
            ),
            SourcePattern(
                "DualPipe/dualpipe/comm.py",
                "async receive helper",
                r"def\s+append_irecv\s*\(",
            ),
            SourcePattern(
                "DualPipe/dualpipe/comm.py",
                "async send helper",
                r"def\s+append_isend\s*\(",
            ),
            SourcePattern(
                "DualPipe/dualpipe/utils.py",
                "weight gradient queue",
                r"class\s+WeightGradStore",
            ),
        ),
    ),
    RepoSurface(
        name="3FS",
        printed_sections="30.7, 30.9-30.11",
        purpose="Storage API, USRBIO, fio plugin, and checkpoint/KV boundaries.",
        required_files=(
            "3FS/src/lib/api/UsrbIo.md",
            "3FS/src/lib/api/hf3fs_usrbio.h",
            "3FS/src/lib/api/UsrbIo.cc",
            "3FS/benchmarks/fio_usrbio/hf3fs_usrbio.cpp",
            "3FS/benchmarks/fio_usrbio/README.md",
            "3FS/benchmarks/storage_bench/StorageBench.cc",
            "3FS/hf3fs_fuse/io.py",
        ),
        required_patterns=(
            SourcePattern(
                "3FS/src/lib/api/hf3fs_usrbio.h",
                "registered file descriptor",
                r"hf3fs_reg_fd",
            ),
            SourcePattern(
                "3FS/src/lib/api/hf3fs_usrbio.h",
                "prepare IO",
                r"hf3fs_prep_io",
            ),
            SourcePattern(
                "3FS/src/lib/api/hf3fs_usrbio.h",
                "submit IOs",
                r"hf3fs_submit_ios",
            ),
            SourcePattern(
                "3FS/src/lib/api/hf3fs_usrbio.h",
                "wait for completions",
                r"hf3fs_wait_for_ios",
            ),
            SourcePattern(
                "3FS/benchmarks/storage_bench/StorageBench.cc",
                "storage benchmark binary",
                r"StorageBench",
            ),
        ),
    ),
    RepoSurface(
        name="SGLang",
        printed_sections="20.5, 20.6, 20.10 and runtime bridges",
        purpose="Optional serving-runtime bridges to kernels, EPLB, DeepEP, and 3FS.",
        required_files=(
            "SGLang/python/sglang/srt/layers/attention/flashmla_backend.py",
            "SGLang/python/sglang/srt/layers/deep_gemm_wrapper/configurer.py",
            "SGLang/python/sglang/srt/eplb/expert_location.py",
            "SGLang/python/sglang/srt/mem_cache/storage/hf3fs/storage_hf3fs.py",
            "SGLang/python/sglang/srt/mem_cache/storage/hf3fs/hf3fs_client.py",
        ),
        required_patterns=(
            SourcePattern(
                "SGLang/python/sglang/srt/layers/attention/flashmla_backend.py",
                "FlashMLA backend",
                r"FlashMLA",
            ),
            SourcePattern(
                "SGLang/python/sglang/srt/layers/deep_gemm_wrapper/configurer.py",
                "DeepGEMM wrapper input",
                r"DeepGemmRunnerInput",
            ),
            SourcePattern(
                "SGLang/python/sglang/srt/eplb/expert_location.py",
                "EPLB initialization bridge",
                r"init_by_eplb",
            ),
            SourcePattern(
                "SGLang/python/sglang/srt/mem_cache/storage/hf3fs/storage_hf3fs.py",
                "HF3FS config variable",
                r"SGLANG_HICACHE_HF3FS_CONFIG_PATH",
            ),
        ),
        optional=True,
    ),
)
