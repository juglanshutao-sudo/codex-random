"""Re-run the pre-registration feasibility check, N=24 tied box only."""
from collections import defaultdict
from fractions import Fraction
from math import comb


def weight(k, t, s):
    if 0 <= s <= k and 0 <= t - s <= 24 - k:
        return comb(k, s) * comb(24 - k, t - s)
    return 0


for rule in ("one", "peek", "ratio"):
    live = {0: Fraction(1)}
    error = work = Fraction(0)
    for t in range(24):
        following = defaultdict(Fraction)
        for s, prob in live.items():
            tail = sum(weight(12, t, j) for j in range(s, t + 1))
            if rule == "ratio":
                hit = weight(16, t, s) >= 20 * weight(12, t, s)
            else:
                hit = (rule == "peek" or t == 12) and 20 * tail <= comb(24, t)
            if hit:
                error += prob
                continue
            work += prob
            for new_s, remaining in ((s + 1, 12 - s), (s, 12 - t + s)):
                if remaining:
                    following[new_s] += prob * Fraction(remaining, 24 - t)
        live = following
    print(rule, error, float(error), float(work))
