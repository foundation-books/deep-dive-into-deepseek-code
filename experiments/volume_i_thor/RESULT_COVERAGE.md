<!-- @generated via scripts/public-source-mirrors.json; do not edit directly.
Canonical source: experiments/volume_i_thor/RESULT_COVERAGE.md -->
# Volume I Result Coverage Ledger

This ledger records intentionally pending result markers that appear in Volume I
chapter drafts. A marker is not a result; it names the exact experiment,
source-refresh pass, or reproducibility record required before the marker may be
replaced by a measured or audited claim.

Record identifiers retain their historical `CH...` prefixes as stable evidence
identities. The Chapter column and narrative references use the current print map.

| Chapter | Marker | Status | Required evidence before replacement |
| --- | --- | --- | --- |
| 9 | `PENDING_RESULT_R1_BENCHMARK_TABLE_AUDIT` | pending | Audit of benchmark table rows for source, model identifier, metric, decoding settings, score, and stated protocol limitations. |

## Excluded Hosted-API Records

These records are kept as tombstones only; no scripts, raw traces, API keys, or
hosted DeepSeek API artifacts are expected in the experiment tree.

| Chapter | Record | Status | Rationale |
| --- | --- | --- | --- |
| 9 | `CH13_R1_API_TRACE_BEHAVIOR` | excluded | Hosted DeepSeek API traces are product-interface observations, not required technology evidence for the R1 chapter. |

## Closed or Integrated Records

| Chapter | Record | Status | Book integration |
| --- | --- | --- | --- |
| 9 | `PENDING_RESULT_R1_DISTILL_SMOKE` | administratively closed unavailable | The exact teacher-to-learner comparison requires the official R1 671B teacher, whose FP8 weights alone exceed four H200s' aggregate device memory. Learner-only rows remain diagnostics and do not become transfer evidence. |
| 9 | `CH13_RTX5090_R1_DISTILL_QWEN_1P5B_N64_2026_07_10` | integrated sampled control | Chapter 9 reports 11/64 content-predicate acceptances on the single pair prompt, while foregrounding 64/64 token-cap hits, 0/64 final markers, and the non-benchmark boundary. |
| 9 | `CH13_RTX5090_R1_DISTILL_QWEN_1P5B_N64_T2048_2026_07_12` | integrated censoring-boundary-closing follow-up | Chapter 9 reports the matched longer-cap row: 44/64 content-predicate acceptances, 16/64 cap hits, and 60/64 recognized final markers. Those aggregate counts guarantee at least 24 accepted marker-bearing samples completed below the cap; the 16 capped samples remain right-censored. |
| 9 | `CH13_RTX5090_R1_DISTILL_QWEN_7B_SGLANG_SMOKE_2026_07_10` | integrated protocol smoke | Chapter 9 reports a protocol-clean 0/4 learner smoke with all four outputs capped; it is not a teacher-to-learner or model-size comparison. |
| 15 | `CH16_BOOLCFG_PATCH_HARNESS_SELFTEST_2026_07_03` | integrated harness validation | Chapter 15 reports that the boolcfg patch harness parser, scope gate, trusted host pytest path, failure classifier, and pass@k arithmetic were validated on deterministic fixture candidates; this is not an OS-isolation claim. |
| 15 | `CH16_BOOLCFG_PATCH_MODEL_SAMPLES_2026_07_03` | integrated model sample | Chapter 15 reports the completed RTX 5090 DeepSeek-Coder 6.7B Instruct n=10-per-interface run: 0/40 candidates passed the strict patch harness, with failure classes separated by interface. |
| 15 | `CH16_BOOLCFG_PATCH_MODEL_SAMPLES_2026_07_09` | integrated diagnostic rerun | Chapter 15 reports the RTX 5090 DeepSeek-Coder 6.7B Instruct diagnostic rerun: 0/40 candidates passed under the same strict patch harness, with a 768-token cap and shifted failure classes. |
| 16 | `CH17_MARKET_SHELF_VQA_5090_JANUS_2026_07_03` | integrated | Chapter 16 reports the local Janus-1.3B VQA answer, exact-count score, timing, and CUDA memory fields. |
| 16 | `CH17_MARKET_SHELF_GENERATION_5090_JANUS_2026_07_03` | integrated | Chapter 16 reports the generated artifact as a spatial-relation failure with timing and CUDA memory fields. |
| 16 | `CH17_MARKET_SHELF_VQA_THOR_BLOCKED_DEPENDENCY_2026_07_03` | integrated blocker | Chapter 16 reports the Jetson Thor GPU visibility and missing-Torch blocker without making an edge latency or memory claim. |
| 16 | `CH17_MARKET_SHELF_VQA_THOR1_JANUS_CONTAINER_2026_07_09` | integrated | Chapter 16 reports the Jetson Thor SGLang-container Janus-1.3B VQA answer, exact-count score, timing, CUDA memory fields, and backend flag. |
| 16 | `CH17_MARKET_SHELF_GENERATION_THOR1_JANUS_CONTAINER_2026_07_09` | integrated | Chapter 16 reports the Jetson Thor SGLang-container Janus-1.3B generated artifact, timing, CUDA memory fields, backend flag, and narrow visual-audit boundary. |
| 16 | `CH17_MARKET_SHELF_JANUS_5090_COMPATIBILITY_RERUN_2026_07_09` | integrated blocker | Chapter 16 reports the RTX 5090 Janus compatibility rerun as a dependency and Python/Transformers runtime blocker, not as a model-output, latency, or memory row. |
| 15 | `CH32_RTX5090_PROMPT_QUALITY_SMOKE_2026_07_09` | integrated invalidated diagnostic | Three generations completed, but the Transformers 5 tokenizer path changed model inputs and leaked byte markers; the reported 0/3 is withdrawn as quality evidence. |
| 15 | `CH32_RTX5090_PROMPT_QUALITY_SUITE_2026_07_10` | integrated invalidated diagnostic | Fifteen generations completed through the same defective tokenizer path; the reported 0/15 is withdrawn rather than treated as a negative model result. |
| 15 | `RTX5090_TRANSFORMERS_V5_DEEPSEEK_CODER_TOKENIZER_DIAGNOSTIC_2026_07_10` | integrated protocol audit | The audit preserves affected artifact hashes, narrows retained runtime fields, and defines the corrected-loader preflight. |
| 15 | `CH31_RTX5090_CODER_1P3B_PROMPT_QUALITY_TOKENIZER_FIXED_2026_07_10` | integrated corrected fixed suite | The corrected tokenizer preflight passed and strict book-owned scorers accepted 2/15 items; this is not a standard benchmark. |
| 15 | `CH31_RTX5090_CODER_6P7B_PROMPT_QUALITY_TOKENIZER_FIXED_2026_07_10` | integrated corrected fixed suite | The corrected tokenizer preflight passed and strict book-owned scorers accepted 0/15 items; the single pass is not a model-size ranking. |
| 19 | `CH20_CH31_RTX5090_SGLANG_CODER_6P7B_SERVER_SMOKE_2026_07_10` | integrated server smoke | Two four-request localhost scenarios completed with bounded TTFT/ITL and cumulative cache observability; this is not capacity or production throughput. |
| 19/15 | `CH20_CH31_RTX5090_SGLANG_CODER_6P7B_OFFERED_LOAD_SWEEP_2026_07_10` | integrated offered-load sweep | Ninety-six matched localhost requests completed at each of 1 and 4 offered req/s with TTFT/ITL records; two points and no emitted scheduler trace do not establish saturation or capacity. |
