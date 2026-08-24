def xor_hash(suffix: tuple[int, ...], multipliers: tuple[int, ...], size: int) -> int:
    value = 0
    for token, multiplier in zip(suffix, multipliers, strict=True):
        value ^= token * multiplier
    return value % size


heads = (
    ((11, 5), 17),
    ((13, 7), 19),
    ((7, 11, 5), 23),
    ((13, 3, 17), 29),
)
suffixes_a = ((3, 5), (3, 5), (9, 3, 5), (9, 3, 5))
suffixes_b = ((4, 4), (4, 4), (8, 4, 4), (8, 4, 4))


def address_tuple(suffixes: tuple[tuple[int, ...], ...]) -> tuple[int, ...]:
    return tuple(
        xor_hash(suffix, *head) for suffix, head in zip(suffixes, heads, strict=True)
    )


addresses_a = address_tuple(suffixes_a)
addresses_b = address_tuple(suffixes_b)
colliding_heads = tuple(
    index + 1
    for index, (left, right) in enumerate(zip(addresses_a, addresses_b, strict=True))
    if left == right
)

assert addresses_a == (5, 4, 7, 12)
assert addresses_b == (5, 2, 0, 3)
assert colliding_heads == (1,)

if __name__ == "__main__":
    print(f"addresses: A={addresses_a}, B={addresses_b}; collisions={colliding_heads}")
