"""V0 quartet test. Run directly with Python; no product code is imported."""
from itertools import product


def by_assignment(allowed, left, right):
    # The four tips can choose independent readings. Given both inner states,
    # minimizing each pendant edge separately is equivalent to all completions.
    return min(
        (x != y) + sum(x not in allowed[i] for i in left)
        + sum(y not in allowed[i] for i in right)
        for x, y in product(range(3), repeat=2)
    )


def fitch_pair(a, b):
    return (a & b, 0) if a & b else (a | b, 1)


def propagated(allowed, left, right):
    a, c = fitch_pair(*(allowed[i] for i in left))
    b, d = fitch_pair(*(allowed[i] for i in right))
    return c + d + fitch_pair(a, b)[1]


def main():
    pairs = [((0, i), tuple(j for j in range(1, 4) if j != i)) for i in range(1, 4)]
    subsets = [frozenset(i for i in range(3) if mask & (1 << i)) for mask in range(1, 8)]
    count = 0
    for col in product(subsets, repeat=4):
        for left, right in pairs:
            assert propagated(col, left, right) == by_assignment(col, left, right)
            count += 1
    cols = [[{0},{0},{1},{1}], [{0},{1},{0},{1}]]
    costs = [[propagated(c, l, r) for c in cols] for l, r in pairs]
    assert costs == [[1, 2], [2, 1], [2, 2]]
    print(f"four leaves, three states, three hand-listed trees: {count} equal scores")
    print("AB|CD, AC|BD, AD|BC costs by site:", costs)
    print("total:", [sum(row) for row in costs], "strict splits: []")
    print("drop site 1 => AC|BD; drop site 2 => AB|CD")


if __name__ == "__main__":
    main()
