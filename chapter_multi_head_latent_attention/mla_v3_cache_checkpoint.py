n_heads = 128
qk_nope_width = 128
qk_rope_width = 64
value_width = 128
kv_latent_width = 512
bytes_per_value = 2  # BF16

per_head_width = qk_nope_width + qk_rope_width + value_width
materialized_values = n_heads * per_head_width
mla_values = kv_latent_width + qk_rope_width
materialized_bytes = materialized_values * bytes_per_value
mla_bytes = mla_values * bytes_per_value
storage_ratio = materialized_bytes / mla_bytes

assert materialized_values == 40_960
assert mla_values == 576
assert (materialized_bytes, mla_bytes) == (81_920, 1_152)
assert round(storage_ratio, 2) == 71.11

if __name__ == "__main__":
    print(
        f"cache bytes: materialized={materialized_bytes:,}, "
        f"MLA={mla_bytes:,}, ratio={storage_ratio:.2f}x"
    )
