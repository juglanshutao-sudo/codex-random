"""Likelihood for a complete, unbounded catalog reported on a magnitude grid."""
import math
from decimal import Decimal, localcontext
from functools import lru_cache

LOG10 = math.log(10.0)
LR95 = 3.841458820694124


def estimates(n, steps, width):
    """Return geometric, naive continuous, and half-bin estimates."""
    if n <= 0 or steps < 0 or width <= 0:
        raise ValueError("require positive event count and width, and nonnegative step sum")
    scale = width * LOG10
    mean = steps / n
    exact = math.log1p(n / steps) / scale if steps else math.inf
    naive = 1 / (mean * scale) if steps else math.inf
    return exact, naive, 1 / ((mean + 0.5) * scale)


def loglik(n, steps, x):
    """Log likelihood at dimensionless rate x = b * width * ln(10)."""
    return n * math.log(-math.expm1(-x)) - steps * x


def high_count_interval(n, steps):
    # At very large n, an O(1) likelihood drop vanishes when subtracted from
    # an absolute log likelihood rounded in binary64. Bisect using decimal arithmetic.
    with localcontext() as ctx:
        ctx.prec = 64
        one = Decimal(1)
        count, total = Decimal(n), Decimal(steps)
        best = (one + count / total).ln()
        def likelihood(x):
            return count * (one - (-x).exp()).ln() - total * x
        target = likelihood(best) - Decimal(str(LR95))/2
        high = best*2
        while likelihood(high) > target:
            high *= 2
        def solve(a, b, rising):
            for _ in range(104):
                mid = (a+b)/2
                if (likelihood(mid) < target) == rising:
                    a = mid
                else:
                    b = mid
            return float((a+b)/2)
        return solve(Decimal(0), best, True), solve(best, high, False)


@lru_cache(maxsize=65536)
def rate_interval(n, steps):
    if n <= 0 or steps < 0:
        raise ValueError("invalid sufficient statistics")
    if max(n, steps) > 10**24:
        raise ValueError("event count and summed bin steps must each be at most 10^24 for reported intervals")
    if steps and (n >= 10**7 or steps >= 10**12):
        return high_count_interval(n, steps)
    if steps == 0:
        return -math.log(-math.expm1(-LR95 / (2 * n))), math.inf
    best = math.log1p(n / steps)
    target = loglik(n, steps, best) - LR95 / 2

    def root(a, b, rising):
        for _ in range(56):
            mid = (a + b) / 2
            if (loglik(n, steps, mid) < target) == rising:
                a = mid
            else:
                b = mid
        return (a + b) / 2

    high = best * 2
    while loglik(n, steps, high) > target:
        high *= 2
    return root(0, best, True), root(best, high, False)


def interval(n, steps, width):
    if width <= 0:
        raise ValueError("width must be positive")
    return tuple(x / (width * LOG10) for x in rate_interval(n, steps))


def simulate(rng, n, width, b=1.0):
    # Starting at the physical lower bin edge and rounding to its nearest
    # centre gives floor(excess/width); this avoids floating centre comparisons.
    return [math.floor(rng.expovariate(b * LOG10) / width) for _ in range(n)]
