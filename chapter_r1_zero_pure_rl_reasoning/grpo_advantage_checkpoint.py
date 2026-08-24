from math import sqrt


def group_advantages(
    rewards: list[float],
) -> tuple[float, float, list[float]]:
    mean = sum(rewards) / len(rewards)
    if min(rewards) == max(rewards):
        return mean, 0.0, [0.0] * len(rewards)
    squared_deviations = [(reward - mean) ** 2 for reward in rewards]
    variance = sum(squared_deviations) / len(rewards)
    sigma = sqrt(variance)
    advantages = [(reward - mean) / sigma for reward in rewards]
    return mean, sigma, advantages


rewards = [1.1, 0.1, 0.0, 1.0]
mean, sigma, advantages = group_advantages(rewards)
rounded_advantages = [round(value, 3) for value in advantages]

assert round(mean, 2) == 0.55
assert round(sigma, 4) == 0.5025
assert rounded_advantages == [
    1.095,
    -0.896,
    -1.095,
    0.896,
]

if __name__ == "__main__":
    print(f"mean={mean:.2f}; sigma={sigma:.4f}; advantages={rounded_advantages}")
