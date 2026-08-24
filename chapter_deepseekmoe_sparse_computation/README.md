# DeepSeekMoE Routing Capacity Lab

This folder contains CPU-only companion files for the DeepSeekMoE sparse
computation chapter. The lab turns the chapter's four-token routing example
into executable checks for top-k selection, route weights, expert load, capacity
overflow, and imbalance.

## Files

- `moe_routing_capacity_starter.py`: fill the TODO functions for the homework.
- `moe_routing_capacity_solution.py`: reference implementation used by checks.
- `moe_routing_capacity_checkpoint.py`: compact executable listing printed in
  the chapter.
- `test_moe_routing_capacity.py`: dependency-light checks for the reference.

## Run

From this folder:

```sh
python3 moe_routing_capacity_solution.py
python3 test_moe_routing_capacity.py
```

From `code/`, the same check is available as:

```sh
make chapter-code-checks
```
