"""V0 raw experiment: exhaust every continuation of two hand-set nine-card recipes."""
import json
from collections import Counter

def enumerate_paths(row, tickets, depth=0):
    if not row:
        return Counter({"win": 1} if not tickets else {"dead": 1})
    branches = []
    for i, (mark, weight) in enumerate(row):
        if tickets and row[i] == tickets[0]:
            branches.append((f"seal {i+1}", row[:i] + row[i+1:], tickets[1:]))
        if i + 1 == len(row):
            continue
        other, grams = row[i+1]
        if mark == other or weight == grams:
            for top in sorted({mark, other}):
                merged = [(top, weight + grams)]
                branches.append((f"merge {i+1} keep {top}", row[:i]+merged+row[i+2:], tickets))
    if not branches:
        return Counter({"dead": 1})
    total = Counter()
    for move, rest, orders in branches:
        counts = enumerate_paths(rest, orders, depth+1)
        if depth == 0:
            print(move, dict(counts))
        total.update(counts)
    return total

if __name__ == "__main__":
    row = list(zip("AABBBCCCA", [1,2,3,1,1,2,1,1,1]))
    for orders in [[("A",3), ("B",5), ("C",5)], [("A",20), ("B",5), ("C",5)]]:
        print(json.dumps({"row": row, "orders": orders}))
        print(dict(enumerate_paths(row, orders)))
