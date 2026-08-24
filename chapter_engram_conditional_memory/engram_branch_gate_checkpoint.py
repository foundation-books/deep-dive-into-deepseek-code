from math import exp, sqrt

retrieved_a = (1.0, 0.5, 1.5, -1.0)
value_a = (retrieved_a[0] + retrieved_a[1], retrieved_a[2] + retrieved_a[3])

hidden_states = ((1, 1), (1, -1), (-1, -1), (1, -1))
keys = ((1, 1), (1, 1), (1, 1), (1, -1))
scaled_dots = tuple(
    sum(hidden * key for hidden, key in zip(state, branch_key, strict=True)) / sqrt(2)
    for state, branch_key in zip(hidden_states, keys, strict=True)
)
gates = tuple(round(1 / (1 + exp(-score)), 3) for score in scaled_dots)
updates = tuple(tuple(round(gate * value, 3) for value in value_a) for gate in gates)

assert value_a == (1.5, 0.5)
assert gates == (0.804, 0.500, 0.196, 0.804)
assert updates == ((1.206, 0.402), (0.750, 0.250), (0.294, 0.098), (1.206, 0.402))

if __name__ == "__main__":
    print(f"shared value={value_a}; branch gates={gates}; updates={updates}")
