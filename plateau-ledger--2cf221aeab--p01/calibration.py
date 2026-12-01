"""Ordered least-squares calibration with explicit replicate weights."""
from bisect import bisect_left
from dataclasses import dataclass
from math import fsum, isfinite


@dataclass
class Block:
    start: int
    stop: int
    total: float
    count: int

    @property
    def mean(self):
        return self.total / self.count


def calibrate(observations):
    grouped = {}
    for x, y in observations:
        if not (isfinite(x) and isfinite(y)):
            raise ValueError("x and y must be finite")
        grouped.setdefault(x, []).append(y)
    if not grouped:
        raise ValueError("at least one observation is required")
    levels = sorted(grouped)
    means, running, blocks = [], [], []
    for i, x in enumerate(levels):
        b = Block(i, i + 1, fsum(grouped[x]), len(grouped[x]))
        means.append(b.mean)
        running.append(max(running[-1], b.mean) if running else b.mean)
        while blocks and blocks[-1].mean >= b.mean:
            left = blocks.pop()
            b = Block(left.start, b.stop, fsum((left.total, b.total)), left.count + b.count)
        blocks.append(b)
    curves = dict(means=means, running=running,
                  pava=[b.mean for b in blocks for _ in range(b.start, b.stop)])
    return levels, curves, blocks


def predict(xs, ys, x):
    """Interpolate on observed levels; extend endpoint values outside support."""
    if not isfinite(x):
        raise ValueError("query must be finite")
    j = bisect_left(xs, x)
    if j == 0:
        return ys[0]
    if j == len(xs):
        return ys[-1]
    if xs[j] == x:
        return ys[j]
    left, right = xs[j-1], xs[j]
    # Scale opposite-sign endpoints when the unscaled span overflows.
    if not isfinite(right - left):
        left, right, x = left/2, right/2, x/2
    t = (x - left) / (right - left)
    return (1-t)*ys[j-1] + t*ys[j]
