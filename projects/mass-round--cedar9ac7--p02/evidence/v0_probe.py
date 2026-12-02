"""Two-interval sanity check, independent of subsequent production implementation."""
from fractions import Fraction
from itertools import accumulate

quotas = [Fraction(1,2)] * 8
for phase in [Fraction(1,4), Fraction(3,4)]:
    points = [phase + k for k in range(4)]
    cumulative = [0, *accumulate(quotas)]
    counts = [sum(low <= p < high for p in points) for low, high in zip(cumulative, cumulative[1:])]
    print(phase, counts, "alternating group", sum(counts[::2]), "block group", sum(counts[:4]))
