"""Cross-check quota duals from 4-voter permutation frequencies."""
import sys
from fractions import Fraction
from itertools import permutations, product
from math import factorial
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from power import exact

games = 0
relations = set()
for weights in product(range(3), repeat=4):
    for q in range(1, sum(weights) + 1):
        def outcome(order):
            running = 0
            for i in order:
                running += weights[i]
                if running >= q:
                    return i
        singles, joint = [0]*4, [0]*4
        for order in permutations(range(4)):
            i = outcome(order)
            singles[i] += 1
            joint[i] += (outcome(order[::-1]) == i)
        truth = exact(weights, q)
        assert truth.power == tuple(Fraction(c, factorial(4)) for c in singles)
        assert truth.both == tuple(Fraction(c, factorial(4)) for c in joint)
        assert truth == exact(weights, sum(weights)-q+1)
        a, b = truth.risks(2)
        relations.add((a < b) - (a > b))
        games += 1
assert relations == {-1, 0, 1}
print(f'{games} ordered games, 24 permutations each; powers, overlaps and duals agree')
