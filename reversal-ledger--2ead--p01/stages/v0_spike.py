"""Exhaust V0's six unit relays and all length-three drives over 0..3."""
from itertools import combinations, product
import json


def trace(weights, drive):
    signs = {cell: 1 for cell in weights}
    previous = 3
    output = []
    for x in drive:
        for (lo, hi) in weights:
            if x < previous and x <= lo:
                signs[lo, hi] = -1
            elif x > previous and x >= hi:
                signs[lo, hi] = 1
        output.append(sum(signs[c] * w for c, w in weights.items()))
        previous = x
    return output


def last_touch(lo, hi, history):
    for x in reversed(history):
        if x <= lo:
            return -1
        if x >= hi:
            return 1
    return 1


def main():
    grid = range(4)
    cells = list(combinations(grid, 2))
    rows = []
    for unit in cells:
        def tail(i, j):
            h = max(i, j)
            return (1 - trace({unit: 1}, [i, h])[-1]) // 2

        weights = {(i, j): tail(i, j-1) - tail(i+1, j-1)
                   - tail(i, j) + tail(i+1, j) for i, j in cells}
        paths = 0
        max_error = 0
        for drive in product(grid, repeat=3):
            actual = trace({unit: 1}, drive)
            for t, y in enumerate(actual):
                predicted = sum(w * last_touch(*c, drive[:t+1]) for c, w in weights.items())
                max_error = max(max_error, abs(y - predicted))
            paths += 1
        l1 = sum(abs(w - int(c == unit)) for c, w in weights.items())
        if max_error or l1:
            raise ArithmeticError(f"recovery failed for {unit}: {weights}")
        rows.append(dict(unit=unit, paths=paths, weight_l1=l1, max_path_error=max_error))
    print(json.dumps(dict(grid=list(grid), continuation_length=3, units=rows,
                          total_sequences=6*4**3, total_predictions=6*4**3*3), indent=2))


if __name__ == "__main__":
    main()
