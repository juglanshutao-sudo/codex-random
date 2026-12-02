"""Independent small-heap dynamic program. Run with the P02 folder as argument."""
import itertools
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from compact import compare

# State is (pin address, start of two-byte block, address of one-byte block).
def score(n, pin, wide, single):
    used = {pin, wide, wide + 1, single}
    cut = sorted({-1, n} | used)
    return max(b - a - 1 for a, b in zip(cut, cut[1:]))


@lru_cache(None)
def best(n, pin, wide, single, budget):
    outcomes = [(score(n, pin, wide, single), 0)]
    for other_wide, other_single in itertools.product(range(n - 1), range(n)):
        occupied = {pin, other_wide, other_wide + 1, other_single}
        if len(occupied) != 4:
            continue
        moved = (wide != other_wide, single != other_single)
        cost = 2 * moved[0] + moved[1]
        if sum(moved) == 1 and cost <= budget:
            size, spent = best(n, pin, other_wide, other_single, budget - cost)
            outcomes.append((size, spent - cost))  # Negative costs break ties.
    return max(outcomes)


cases = 0
for n in (6, 7, 8):
    for pin, wide, single in itertools.product(range(n), range(n - 1), range(n)):
        if len({pin, wide, wide + 1, single}) < 4:
            continue
        layout = ['.'] * n
        layout[pin], layout[single] = 'P', 's'
        layout[wide:wide + 2] = 'ww'
        for budget in (0, 1, 2, 3):
            out = compare(''.join(layout), 'P', budget, True)['exact']
            assert (out['largest'], -out['copied']) == best(n, pin, wide, single, budget)
            cases += 1
print(f'{cases} layouts/budgets agree on largest run and minimum cost.')
