from math import ceil

scores = [
    [0.10, 0.70, 0.15, 0.05],
    [0.50, 0.20, 0.10, 0.20],
    [0.05, 0.15, 0.35, 0.45],
    [0.40, 0.30, 0.20, 0.10],
]
k = 2
capacity = ceil(len(scores) * k / len(scores[0]))
loads = [0] * len(scores[0])
accepted, dropped = [], []

for token_id, row in enumerate(scores):
    expert_ids = sorted(range(len(row)), key=lambda e: (-row[e], e))[:k]
    selected_total = sum(row[e] for e in expert_ids)
    for rank, expert_id in enumerate(expert_ids):
        route = (
            token_id + 1,
            expert_id + 1,
            rank + 1,
            round(row[expert_id] / selected_total, 6),
        )
        if loads[expert_id] == capacity:
            dropped.append(route)
            continue
        accepted.append(route)
        loads[expert_id] += 1

assert loads == [2, 2, 2, 1]
assert dropped == [(4, 2, 2, 0.428571)]

if __name__ == "__main__":
    print(f"accepted loads={loads}; dropped routes={dropped}")
