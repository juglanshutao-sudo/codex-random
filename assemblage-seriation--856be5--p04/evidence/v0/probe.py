"""Direct reference implementation. Does not import the production solver."""
from itertools import permutations


def scan(rows, order):
    total = 0
    for col in range(len(rows[0])):
        occupied = [i for i, row in enumerate(order) if rows[row][col] == "1"]
        if occupied:
            total += occupied[-1] - occupied[0] + 1 - len(occupied)
    return total


def run():
    chain = ["100", "110", "011", "001"]
    for name, rows, expected in [
        ("chain", chain, (0, 1)), ("reverse", chain[::-1], (0, 1)),
        ("replicate", ["100", "110", "110", "011", "001"], (0, 2)),
        ("empty", ["000"] * 4, (0, 12)), ("triangle", ["110", "101", "011"], (1, 3)),
    ]:
        scores = [scan(rows, p) for p in permutations(range(len(rows))) if p[0] < p[-1]]
        result = (min(scores), scores.count(min(scores)))
        assert result == expected
        print(name, "min_gaps/classes", result, "expected", expected)


if __name__ == "__main__":
    run()
