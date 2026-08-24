from math import exp, log

partial_lse = [1000.0, 999.0]
partial_output = [(1.0, 0.0), (0.0, 1.0)]
maximum = max(partial_lse)
normalizer = sum(exp(lse - maximum) for lse in partial_lse)
global_lse = maximum + log(normalizer)
weights = [exp(lse - global_lse) for lse in partial_lse]
output = tuple(
    sum(
        weight * partial[column]
        for weight, partial in zip(weights, partial_output, strict=True)
    )
    for column in range(2)
)

assert round(global_lse, 6) == 1000.313262
rounded_output = tuple(round(value, 6) for value in output)
assert rounded_output == (0.731059, 0.268941)

if __name__ == "__main__":
    print(f"global LSE={global_lse:.6f}; combined output={rounded_output}")
