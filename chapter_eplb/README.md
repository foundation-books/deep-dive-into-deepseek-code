# EPLB Placement Reference

This dependency-free companion implements the chapter's small placement model.
It assigns extra physical slots to the logical expert with the largest current
load per replica, forms modeled per-replica weights, greedily packs equal
numbers of replicas onto devices, and validates physical-to-logical and inverse
maps.

The modeled split assumes equal load across replicas. The result is not a
migration protocol, live cutover, DeepEP traffic trace, hardware measurement,
optimal-packing proof, or throughput claim. The algorithmic boundary follows
the EPLB revision recorded in the book's source basis.

## Files

- `eplb_placement_starter.py`: placement exercise scaffold.
- `eplb_placement_reference.py`: allocation, packing, and map validation.
- `eplb_placement_solution.py`: runnable solution paired with the starter.
- `eplb_placement_checkpoint.py`: compact JSON report.
- `fixtures/placement_case.json`: fixed four-expert placement input.
- `test_eplb_placement_reference.py`: invariant and rejection checks.

## Run

```sh
python3 eplb_placement_checkpoint.py
python3 test_eplb_placement_reference.py
```
