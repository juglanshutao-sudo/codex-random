"""V0 check: deterministic tie handling and the smallest possible rank."""
from itertools import permutations
from fractions import Fraction

def p_value(calibration, new):
    return Fraction(1 + sum(old >= new for old in calibration), len(calibration) + 1)

# Enumerate all held-out rank positions in a small class.
values = (0.1, 0.2, 0.2, 0.9)
trials = [p_value(order[:-1], order[-1]) for order in permutations(values)]
alpha = Fraction(1, 4)
assert min(trials) == alpha
assert sum(p > alpha for p in trials) == 18
assert p_value([0.2, 0.2, 0.2], 0.2) == 1
print("n_cal=3, alpha=1/4, 18/24 includes, floor=1/4, all tied gives p=1")
