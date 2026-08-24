from math import cos, pi, sin


def dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


def rotate(pair: tuple[float, float], angle: float) -> tuple[float, float]:
    c, s = cos(angle), sin(angle)
    return (c * pair[0] - s * pair[1], s * pair[0] + c * pair[1])


q_nope, k_nope = (1.0, 2.0), (3.0, 1.0)
q_rope = k_rope = (1.0, 0.0)
theta = pi / 2


def split_score(relative_offset: int) -> tuple[float, float, float]:
    nope = dot(q_nope, k_nope)
    rope = dot(q_rope, rotate(k_rope, relative_offset * theta))
    return nope, rope, nope + rope


def rounded(values: tuple[float, ...]) -> tuple[float, ...]:
    return tuple(round(value, 12) for value in values)


one_behind = split_score(-1)
two_behind = split_score(-2)
one_behind_rounded = rounded(one_behind)
two_behind_rounded = rounded(two_behind)

assert one_behind_rounded == (5.0, 0.0, 5.0)
assert two_behind_rounded == (5.0, -1.0, 4.0)

if __name__ == "__main__":
    print(
        "scores (NoPE, RoPE, total): "
        f"one-behind={one_behind_rounded}, two-behind={two_behind_rounded}"
    )
