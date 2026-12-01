"""Independent V0 probe: enumerate all monotone grid paths and their middle crossings."""
from itertools import product
from collections import defaultdict


def crossing_costs(old, new):
    mid = len(old) // 2
    costs = defaultdict(list)

    def walk(i, j, cost, crossings):
        if i == mid:
            crossings = crossings + (j,)
        if i == len(old) and j == len(new):
            for col in crossings:
                costs[col].append(cost)
            return
        if i < len(old):
            walk(i + 1, j, cost + 1, crossings)
        if j < len(new):
            walk(i, j + 1, cost + 1, crossings)
        if i < len(old) and j < len(new):
            walk(i + 1, j + 1, cost + (old[i] != new[j]), crossings)

    walk(0, 0, 0, ())
    return {col: min(values) for col, values in costs.items()}


def brute(old, new):
    if not old or not new:
        return len(old) + len(new)
    return min(1 + brute(old[1:], new),
               1 + brute(old, new[1:]),
               (old[0] != new[0]) + brute(old[1:], new[1:]))


def main():
    pairs = ambiguous = 0
    witness = None
    for n in (2, 3):
        for m in range(4):
            for old in product("ab", repeat=n):
                for new in product("ab", repeat=m):
                    mid = n // 2
                    actual = crossing_costs(old, new)
                    predicted = {j: brute(old[:mid], new[:j]) + brute(old[mid:], new[j:])
                                 for j in range(m + 1)}
                    if predicted != actual:
                        raise RuntimeError((old, new, actual, predicted))
                    optimal = [j for j in sorted(actual) if actual[j] == min(actual.values())]
                    if len(optimal) > 1:
                        ambiguous += 1
                        witness = witness or ("".join(old), "".join(new), optimal, min(actual.values()))
                    pairs += 1
    print(f"verified={pairs} ambiguous={ambiguous} first_witness={witness}")


if __name__ == "__main__":
    main()
