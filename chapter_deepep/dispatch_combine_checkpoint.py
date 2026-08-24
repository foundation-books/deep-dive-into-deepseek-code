# token_id, route_slot, expert_id, destination_rank
routes = (
    (0, 0, 1, 0),
    (0, 1, 6, 3),
    (1, 0, 2, 1),
    (1, 1, 7, 3),
    (2, 0, 4, 2),
    (2, 1, 5, 2),
    (3, 0, 0, 0),
    (3, 1, 3, 1),
)

grouped: dict[tuple[int, int], list[tuple[int, int]]] = {}
for token_id, route_slot, expert_id, destination_rank in routes:
    key = (token_id, destination_rank)
    grouped.setdefault(key, []).append((route_slot, expert_id))

records = tuple(
    (token_id, rank, f"x{token_id}", tuple(route_slots))
    for (token_id, rank), route_slots in sorted(grouped.items())
)
token_2_rank_2 = next(record for record in records if record[:2] == (2, 2))

assert len(records) == 7
assert token_2_rank_2 == (2, 2, "x2", ((0, 4), (1, 5)))

if __name__ == "__main__":
    print(f"token 2 -> rank 2: payload={token_2_rank_2[2]}, routes={token_2_rank_2[3]}")
