"""Independent feasibility probe: direct combinations, then quotient reflection."""
from itertools import combinations

for order in (4, 5):
    for length in range(order - 1, 12):
        accepted = []
        tried = 0
        for inner in combinations(range(1, length), order - 2):
            tried += 1
            marks = (0, *inner, length)
            gaps = {b - a for a, b in combinations(marks, 2)}
            if len(gaps) == order * (order - 1) // 2:
                accepted.append(marks)
        classes = {min(row, tuple(length - x for x in reversed(row))) for row in accepted}
        print(order, length, tried, len(accepted), sorted(classes))
        if accepted:
            assert (length, len(classes)) == {4: (6, 1), 5: (11, 2)}[order]
            break
