# TileKernels MoE Route-Map Lab

This dependency-free CPU companion follows the chapter's three-stage MoE
surface: valid token/route slots are mapped into aligned expert-major segments,
token rows are expanded through the forward and inverse maps, and weighted
expert results are reduced back to token order.

The lab validates route identity and padding, not TileLang compilation,
generated PTX/SASS, GPU execution, distributed expert communication, numerical
tolerance on a real kernel, or performance.

## Files

- `moe_route_map_starter.py`: exercise scaffold.
- `moe_route_map_reference.py`: mapping, expansion, and reduction reference.
- `moe_route_map_solution.py`: runnable solution paired with the starter.
- `moe_route_map_checkpoint.py`: compact JSON report.
- `fixtures/moe_route_map_case.json`: fixed top-2 route and token rows.
- `test_moe_route_map_reference.py`: identity, padding, and rejection checks.

## Run

```sh
python3 moe_route_map_checkpoint.py
python3 test_moe_route_map_reference.py
```
