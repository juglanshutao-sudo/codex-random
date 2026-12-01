"""One-dimensional function-value quadrature. No benchmark-family information here."""
from dataclasses import dataclass
from fractions import Fraction
from sys import float_info
from heapq import heappop, heappush
from math import fsum, isfinite
from random import Random


@dataclass
class Result:
    estimate: float
    indicator: float | None
    status: str
    samples: dict[float, float]


class Oracle:
    def __init__(self, function, cap):
        if type(cap) is not int or cap < 1:
            raise ValueError("cap must be a positive integer")
        self.function, self.cap = function, cap
        self.samples = {}

    def __call__(self, x):
        if x not in self.samples:
            if len(self.samples) == self.cap:
                raise RuntimeError("evaluation budget exceeded")
            value = self.function(x)
            if not isfinite(value):
                raise ValueError(f"nonfinite function value at x={x}")
            self.samples[x] = value
        return self.samples[x]


def panel(f, left, right):
    mid = (left + right) / 2
    a, b, c = f(left), f(mid), f(right)
    q, r = f((left + mid) / 2), f((mid + right) / 2)
    h = right - left
    # Preserve the original rounding for normal benchmark values. At the edge of
    # binary64 the unscaled stencil can overflow even for a constant integrand.
    if max(abs(v) for v in (a, b, c, q, r)) > float_info.max / 16:
        a, b, c, q, r = map(Fraction, (a, b, c, q, r))
        width = Fraction(h)
        coarse_exact = width * (a + 4 * b + c) / 6
        fine_exact = width * (a + 4 * q + 2 * b + 4 * r + c) / 12
        correction_exact = (fine_exact - coarse_exact) / 15
        return -float(abs(correction_exact)), -h, left, right, float(fine_exact + correction_exact)
    coarse = h * (a + 4 * b + c) / 6
    fine = h * (a + 4 * q + 2 * b + 4 * r + c) / 12
    correction = (fine - coarse) / 15
    return -abs(correction), -h, left, right, fine + correction


def adaptive(function, cap, tol=0.01, panels=1, force=False):
    f = Oracle(function, cap)
    if not isfinite(tol) or tol < 0:
        raise ValueError("tolerance must be finite and nonnegative")
    if type(panels) is not int or panels < 1 or panels & (panels - 1):
        raise ValueError("initial panel count must be a power of two")
    if 4 * panels + 1 > cap:
        raise ValueError("budget is too small for the requested initial panels")
    queue = []
    for i in range(panels):
        heappush(queue, panel(f, i / panels, (i + 1) / panels))
    fixed_values, fixed_errors = [], []
    while True:
        error = fsum(fixed_errors) - fsum(p[0] for p in queue)
        if not force and error <= tol:
            status = "tolerance"
            break
        if len(f.samples) + 4 > cap:
            status = "budget"
            break
        if not queue:
            status = "resolution"
            break
        neg_error, _, a, b, value = heappop(queue)
        m = (a + b) / 2
        old = (a, (a+m)/2, m, (m+b)/2, b)
        if any(not left < (left+right)/2 < right for left, right in zip(old, old[1:])):
            # Keep this leaf in the integral. Spend the next four calls elsewhere.
            fixed_values.append(value)
            fixed_errors.append(-neg_error)
            continue
        heappush(queue, panel(f, a, m))
        heappush(queue, panel(f, m, b))
    return Result(fsum(fixed_values + [p[4] for p in queue]), error, status, f.samples)


def uniform(function, cap, seed=None):
    f = Oracle(function, cap)
    rng = Random(seed) if seed is not None else None
    for i in range(cap):
        offset = rng.random() if rng is not None else 0.5
        f((i + offset) / cap)
    try:
        mean = fsum(f.samples.values()) / cap
    except OverflowError:
        # The mean of finite values is representable even when their sum is not.
        mean = float(sum(map(Fraction, f.samples.values()), Fraction()) / cap)
    return Result(mean, None, "budget", f.samples)
