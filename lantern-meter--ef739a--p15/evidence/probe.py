"""Tiny exhaustive V0 baseline, separate from the score compiler."""
from itertools import combinations


def arrange(marks, meter):
    for indices in combinations(range(len(meter)), len(marks)):
        occupied = dict(zip(indices, marks))
        cost = 0
        for slot, weight in enumerate(meter):
            mark = occupied.get(slot)
            if mark is None:
                cost += {'S': 3, 'w': 2, '.': 0}[weight]
            elif mark == '|':
                cost += {'S': 3, 'w': 1, '.': 0}[weight]
            elif weight == '.':
                break
            else:
                cost += 0 if (mark == '+') == (weight == 'S') else 6
        else:
            yield cost, indices


for marks, meter, expected in [('-+', 'SwS', (1, 2)), ('-|+', 'w.S', (0, 1, 2))]:
    variants = list(arrange(marks, meter))
    print('input', marks, 'meter', meter, 'valid (cost, slots)', variants)
    best = min(variants)
    print('selected', best)
    assert best[1] == expected
