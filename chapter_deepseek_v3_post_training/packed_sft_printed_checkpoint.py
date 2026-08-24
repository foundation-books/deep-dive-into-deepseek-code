"""Printed checkpoint for Chapter 7's packed-SFT calculation."""

from packed_sft_checkpoint import build_toy_report


report = build_toy_report()

assert report["sample_ids"] == ("A", "A", "A", "B", "B")
assert report["loss_mask"] == (0, 1, 1, 0, 1)
assert report["supervised_token_count"] == 3
assert abs(report["masked_mean_nll"] - 0.5) < 1e-12
assert report["prevented_causal_leak_edges"] == 6

print("sample ids:", " ".join(report["sample_ids"]))
print("B's first token attention row:", " ".join(report["attention_mask"][3]))
print("loss mask:", " ".join(str(bit) for bit in report["loss_mask"]))
print("supervised-token denominator:", report["supervised_token_count"])
print("masked mean NLL:", f"{report['masked_mean_nll']:.1f}")
print("prevented causal cross-sample edges:", report["prevented_causal_leak_edges"])
