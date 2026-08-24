# Volume II Panther Cluster-Harness Map

This reader-facing map explains the maintained cluster surfaces used by the
Volume II benchmarking discussion. It does not redistribute site-specific
Slurm account settings, private device inventories, raw run directories, or
reviewed result artifacts.

| Evidence role | Slurm entry point | Run driver |
| --- | --- | --- |
| Distributed MoE card | `panther_volume_ii_moe_h200.sbatch` | `run_panther_volume_ii_moe.sh` |
| Single-request serving trace | `panther_serving_trace_h200.sbatch` | `run_panther_serving_trace.sh` |
| EPLB placement and DualPipe overlap | `panther_eplb_dualpipe_h200.sbatch` | `run_panther_eplb_dualpipe.sh` |

The Slurm entry points bind queue resources and delegate to the corresponding
run drivers. The distributed MoE driver records environment, topology, EPLB
placement, deterministic DualPipe schedule arithmetic, and optional DeepEP
checks. The serving-trace driver records one selected model and runtime path,
including request, cache, timing, and environment fields.

Raw job output belongs in an ignored raw-run tree. Only reviewed result records
that satisfy the book's workload, environment, metric, and interpretation-limit
contracts enter the reviewed-results tree and source-basis metadata. A blocked
row remains diagnostic evidence; it is not promoted to a throughput or
compatibility claim.
