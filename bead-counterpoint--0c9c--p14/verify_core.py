"""Enumerate Latin squares of order 4 independently, including all relabelings."""
import itertools
from collections import Counter
from cycles import cycles, switch


def squares(rows=()):
    if len(rows) == 4:
        yield [list(row) for row in rows]
        return
    for candidate in itertools.permutations("abcd"):
        if all(all(old != new for old, new in zip(row, candidate)) for row in rows):
            yield from squares((*rows, candidate))


def main():
    counts = Counter()
    for grid in squares():
        counts["squares"] += 1
        for a, b in itertools.combinations(range(1, 5), 2):
            for orbit in cycles(grid, a, b):
                if len(orbit) == 4:
                    try:
                        switch(grid, a, b, orbit[0])
                    except ValueError:
                        counts["whole_rejected"] += 1
                    else:
                        raise AssertionError("whole-row swap allowed")
                    continue
                result, beats = switch(grid, a, b, orbit[0])
                assert all(set(row) == set("abcd") for row in result + list(zip(*result)))
                assert switch(result, a, b, orbit[-1])[0] == grid
                assert sum(x != y for p, q in zip(grid, result) for x, y in zip(p, q)) == 2 * len(beats)
                counts["switches"] += 1
    assert counts["squares"] == 576
    print(dict(counts))


if __name__ == "__main__":
    main()
