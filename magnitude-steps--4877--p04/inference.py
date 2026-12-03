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


@lru_cache(maxsize=4096)
def small_exact_limits(n, steps):
    """Equal-tailed limits for a sum of n geometric counts, in rate units."""
    if not 1 <= n <= 64 or not 0 <= steps <= 10**24:
        raise ValueError("exact small-catalog limits require 1 to 64 events and at most 10^24 summed steps")

    def invert(failures, target):
        # P(S > failures) = P(Bin(n + failures, 1-exp(-x)) < n).
        trials = n + failures
        weights = [math.log(math.comb(trials, j)) for j in range(n)]
        def survival(x):
            log_success = math.log(-math.expm1(-x))
            return math.fsum(math.exp(w + j*log_success - (trials-j)*x)
                             for j, w in enumerate(weights))
        low, high = 0.0, math.log1p(n/(failures+1))
        while survival(high) > target:
            high *= 2
        for _ in range(60):
            mid = (low+high)/2
            if survival(mid) > target:
                low = mid
            else:
                high = mid
        return (low+high)/2

    return invert(steps, 0.975), invert(steps-1, 0.025) if steps else math.inf


def simulate(rng, n, width, b=1.0):
    # Starting at the physical lower bin edge and rounding to its nearest
    # centre gives floor(excess/width); this avoids floating centre comparisons.
    return [math.floor(rng.expovariate(b * LOG10) / width) for _ in range(n)]
