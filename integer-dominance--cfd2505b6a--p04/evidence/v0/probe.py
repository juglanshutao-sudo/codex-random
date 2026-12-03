"""最小实验：方形容量下的整数枚举，尺度统一后仅需比较整数。"""
from itertools import product
from json import dumps


def probe(cap, a, b):
    def fits(i, j):
        return all(i * x + j * y <= cap for x, y in zip(a, b))

    def score(i, j):
        return sorted([i * max(a), j * max(b)])

    possible = [(i, j) for i in range(cap + 1) for j in range(cap + 1) if fits(i, j)]
    fair = max(score(*p) for p in possible)
    i = j = 0
    path = []
    while fits(i + 1, j) or fits(i, j + 1):
        if fits(i + 1, j) and (not fits(i, j + 1) or i * max(a) <= j * max(b)):
            i += 1
            path.append("A")
        else:
            j += 1
            path.append("B")
    return dict(cap=cap, a=a, b=b, feasible=len(possible), greedy=[i, j],
                path="".join(path), fair=[p for p in possible if score(*p) == fair],
                greedy_min=score(i,j)[0], best_min=fair[0], share_denominator=cap,
                max_jobs=max(map(sum, possible)))


hand = probe(12, (6, 1), (1, 1))
strict_min_gap = None
tie_loss = None
count = 0
for spec in product(range(1, 6), repeat=4):
    found = probe(8, spec[:2], spec[2:])
    count += 1
    if found["greedy_min"] < found["best_min"] and strict_min_gap is None:
        strict_min_gap = found
    if tuple(found["greedy"]) not in found["fair"] and tie_loss is None and min(found["greedy"]):
        tie_loss = found
print(dumps({"hand": hand, "scanned": count, "strict_min_gap": strict_min_gap,
             "first_lexicographic_loss_with_both_admitted": tie_loss}, indent=2))
