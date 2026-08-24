# Format-Aware Low-Precision Lab

This dependency-free companion makes three concrete representation records
executable: E4M3FN byte codes, E2M1 four-bit codes, and an NVFP4-style
two-level record with E2M1 payload nibbles, one E4M3FN block scale per sixteen
values, and a declared tensor scale. It exposes payload codes, packing order,
scale ownership, reconstruction, and maximum absolute error.

The implementation is a CPU teaching oracle for finite code points. It does
not model every hardware special-value or rounding mode, run a DeepGEMM FP4
kernel, establish an SM100 result, reproduce a production scale recipe, or
define a dtype-wide tolerance.

## Files

- `format_quant_starter.py`: exercise scaffold.
- `format_quant_reference.py`: E4M3FN, E2M1, packing, and scale reference.
- `format_quant_solution.py`: runnable solution paired with the starter.
- `format_quant_checkpoint.py`: compact JSON record.
- `fixtures/format_quant_case.json`: fixed block and NVFP4-style record.
- `test_format_quant_reference.py`: code-point, packing, saturation, and scale checks.

## Run

```sh
python3 format_quant_checkpoint.py
python3 test_format_quant_reference.py
```
