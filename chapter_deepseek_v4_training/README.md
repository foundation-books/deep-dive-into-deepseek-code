# Rectangular Muon Channel Checkpoint

This standard-library checkpoint reproduces the three singular-channel trace
in Section 13.4. It applies the recorded eight aggressive and two cleanup
polynomial steps, then checks the finite orthogonality residual and shape-scaled
RMS. The program is arithmetic over the chapter's authored rectangular matrix;
it does not execute a training optimizer or benchmark a kernel.

## Files

- `muon_channel_checkpoint.py`: the compact program printed in Section 13.4.
- `test_muon_channel_checkpoint.py`: schedule and one-cleanup-step checks.

## Run

```sh
python3 muon_channel_checkpoint.py
python3 test_muon_channel_checkpoint.py
```
