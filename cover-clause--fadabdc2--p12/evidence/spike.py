"""Enumerate one complete two-input cube universe to decide feasibility of tied proofs."""
from itertools import product, combinations


def solve(neg_a):
    rows = ["00", "01", "10", "11"]
    legal = {}
    for cube in map("".join, product("-01", repeat=2)):
        hits = {i for i, word in enumerate(rows)
                if all(c in ("-", b) for c, b in zip(cube, word))}
        if 0 in hits and 3 not in hits:
            cost = 1 + sum(neg_a if i == 0 and c == "0" else 1
                           for i, c in enumerate(cube) if c != "-")
            legal[cube] = cost
    prices = [(sum(legal[c] for c in group), group)
              for r in range(1, len(legal) + 1) for group in combinations(legal, r)]
    best = min(cost for cost, _ in prices)
    winners = [group for cost, group in prices if cost == best]
    print(f"A=0 literal costs {neg_a}: {legal}, optimum {best}, winners {winners}")
    return best, winners


if __name__ == "__main__":
    assert solve(1) == (2, [("-0",), ("0-",)])
    assert solve(3) == (2, [("-0",)])
