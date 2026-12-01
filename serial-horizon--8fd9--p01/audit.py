"""Independent small-space oracle: enumerate subsets without assuming a maximum law."""
from fractions import Fraction
from itertools import combinations
from functools import lru_cache
from math import comb

from horizon import estimate, upper_bound


def audit(limit=12):
    bounds = lru_cache(None)(upper_bound)
    rows = []
    for n in range(1, limit + 1):
        for k in range(1, n + 1):
            maxima = [max(draw) for draw in combinations(range(1, n + 1), k)]
            total = len(maxima)
            baseline_bias = Fraction(sum(maxima), total) - n
            corrected_bias = sum(estimate(m, k) - n for m in maxima) / total
            if corrected_bias != 0 or baseline_bias != -Fraction(n - k, k + 1):
                raise ArithmeticError("unbiasedness or baseline expectation failed")
            for level in (Fraction(1, 2), Fraction(4, 5), Fraction(19, 20)):
                hits = sum(m <= n <= bounds(m, k, level) for m in maxima)
                coverage = Fraction(hits, total)
                if coverage < level:
                    raise ArithmeticError("undercoverage")
                for m in set(maxima):
                    u = bounds(m, k, level)
                    tail = Fraction(comb(m, k), comb(u, k))
                    next_tail = Fraction(comb(m, k), comb(u + 1, k))
                    if not next_tail <= 1 - level < tail:
                        raise ArithmeticError("incorrect inversion boundary")
                rows.append(dict(n=n, k=k, confidence=str(level), total=total, hits=hits,
                                 coverage=str(coverage), max_bias=str(baseline_bias),
                                 corrected_bias=str(corrected_bias)))
    return rows
