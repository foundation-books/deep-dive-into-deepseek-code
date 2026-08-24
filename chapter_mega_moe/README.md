# Mega MoE logical reference

This dependency-free CPU companion checks the Mega MoE obligations that can be
expressed without CUDA:

- a modular route-by-route composition and a schedule-reordered fused
  composition produce the same token outputs;
- each retained route contributes exactly once to its source token and route
  slot;
- a physical pool slot cannot be reused while its prior generation is live;
- combine rejects a missing route contribution; and
- a barrier rejects an arrival tagged with a stale generation.

Run from the companion-code root:

    python3 chapter_mega_moe/test_mega_moe_reference.py

The fixture is not an SM100 emulator or performance model. It does not
implement symmetric GPU memory, NVLink, FP8/FP4 formats, UE8M0 packing, TMA,
Tensor Memory, warp specialization, or DeepGEMM's CUDA scheduler. It isolates
the output, ownership, reuse, and generation invariants used by the manuscript.
