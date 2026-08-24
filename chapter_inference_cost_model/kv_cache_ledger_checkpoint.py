def cache_bytes(layers: int, positions: int, width: int, element_bytes: int) -> int:
    return layers * positions * width * element_bytes


layers, element_bytes = 2, 2
prompt_lengths = (6, 3)
decoded_lengths = tuple(length + 2 for length in prompt_lengths)
prefill_positions = sum(prompt_lengths)
decoded_positions = sum(decoded_lengths)

mha_width = 2 * (4 + 4)
mqa_width = 1 * (4 + 4)
latent_width = 3

cache_ledger = {
    "MHA": (
        cache_bytes(layers, prefill_positions, mha_width, element_bytes),
        cache_bytes(layers, decoded_positions, mha_width, element_bytes),
    ),
    "MQA": (
        cache_bytes(layers, prefill_positions, mqa_width, element_bytes),
        cache_bytes(layers, decoded_positions, mqa_width, element_bytes),
    ),
    "latent": (
        cache_bytes(layers, prefill_positions, latent_width, element_bytes),
        cache_bytes(layers, decoded_positions, latent_width, element_bytes),
    ),
}

assert cache_ledger == {
    "MHA": (576, 832),
    "MQA": (288, 416),
    "latent": (108, 156),
}

if __name__ == "__main__":
    print(f"cache bytes (prefill, decoded): {cache_ledger}")
