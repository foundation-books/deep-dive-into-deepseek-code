fixed_components = {
    "embedding, head, final norm": 1_853_365_248,
    "MLA blocks and block norms": 11_414_421_504,
    "dense FFNs": 1_189_085_184,
    "MoE gates": 106_445_312,
    "shared experts": 2_554_331_136,
}
routed_components = {
    "all 256 experts": 653_908_770_816,
    "eight active experts": 20_434_649_088,
}
rank_components = {
    "vocabulary rows and final norm": 115_842_048,
    "replicated plus rank-sharded MLA": 1_580_089_344,
    "rank-sharded dense FFNs": 74_317_824,
    "replicated MoE gates": 106_445_312,
    "rank-sharded shared experts": 159_645_696,
    "rank-sharded routed experts": 40_869_298_176,
}

fixed = sum(fixed_components.values())
stored = fixed + routed_components["all 256 experts"]
active = fixed + routed_components["eight active experts"]
rank_local = sum(rank_components.values())

assert (stored, active, rank_local) == (671_026_419_200, 37_552_297_472, 42_905_638_400)

if __name__ == "__main__":
    print(f"stored={stored:,}; active={active:,}; rank-local={rank_local:,}")
