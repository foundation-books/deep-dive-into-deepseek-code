# DualPipe Schedule Checker

This dependency-free companion models a pipeline schedule as explicit
`(phase, stage, microbatch, slot)` actions. It validates forward and backward
dependencies, rejects duplicate work or occupied stage/slot cells, counts idle
stage-slots, and records maximum live activation states. The fixed fixture is a
four-stage, eight-microbatch fill/drain schedule.

This is an abstract schedule checker, not the released DualPipe runtime. It
does not model communication, fused forward/backward callbacks, CUDA streams,
memory bytes, measured overlap, or throughput. The public DualPipe scaffold and
revision remain recorded in the book's source basis.

## Files

- `dualpipe_schedule_starter.py`: dependency-checking exercise scaffold.
- `dualpipe_schedule_reference.py`: schedule builder and validator.
- `dualpipe_schedule_solution.py`: runnable solution paired with the starter.
- `dualpipe_schedule_checkpoint.py`: compact JSON report.
- `fixtures/schedule_case.json`: fixed four-stage input.
- `test_dualpipe_schedule_reference.py`: legality, bubble, and rejection checks.

## Run

```sh
python3 dualpipe_schedule_checkpoint.py
python3 test_dualpipe_schedule_reference.py
```
