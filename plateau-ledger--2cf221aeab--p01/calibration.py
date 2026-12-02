"""Ordered least-squares calibration with explicit replicate weights."""
from bisect import bisect_left
from dataclasses import dataclass
from math import isfinite


@dataclass
class Block:
    start: int
    stop: int
    total: int
    count: int

    @property
    def mean(self):
        return self.total / (self.count << 1074)


def calibrate(observations, *, audit=None):
    grouped = {}
    for x, y in observations:
        if not (isfinite(x) and isfinite(y)):
            raise ValueError("x and y must be finite")
        # Each binary64 is an exact integer multiple of 2**-1074.
        # Accumulation preserves cancellation across any subsequent block merges.
        numerator, denominator = y.as_integer_ratio()
        units = numerator << (1075 - denominator.bit_length())
        if x in grouped:
            grouped[x][0] += units
            grouped[x][1] += 1
        else:
            grouped[x] = [units, 1]
    if not grouped:
        raise ValueError("at least one observation is required")
    levels = sorted(grouped)
    means, running, blocks = [], [], []
    for i, x in enumerate(levels):
        total, count = grouped[x]
        b = Block(i, i + 1, total, count)
        means.append(b.mean)
        running.append(max(running[-1], b.mean) if running else b.mean)
        while blocks and blocks[-1].total * b.count >= b.total * blocks[-1].count:
            left = blocks.pop()
            b = Block(left.start, b.stop, left.total + b.total, left.count + b.count)
        blocks.append(b)
    curves = dict(means=means, running=running,
                  pava=[b.mean for b in blocks for _ in range(b.start, b.stop)])
    if audit is not None:
        audit.extend(block_certificate(b, levels, grouped) for b in blocks)
    return levels, curves, blocks


def block_certificate(block, levels, grouped):
    """Check every internal prefix against its fitted block's exact mean.

    Scale each cumulative residual by N times the largest absolute group total.
    Integer arithmetic certifies residual signs and the block total exactly.
    """
    peak = minimum = None
    peak_level = None
    cumulative = 0
    scale = max(abs(grouped[levels[i]][0]) for i in range(block.start,block.stop))
    for i in range(block.start,block.stop):
        group_sum, group_count = grouped[levels[i]]
        cumulative += group_sum * block.count - block.total * group_count
        if i+1 < block.stop:
            minimum = cumulative if minimum is None else min(minimum,cumulative)
            if peak is None or cumulative > peak:
                peak, peak_level = cumulative, levels[i]
    # Prefix residual = cumulative / N in signal units (scaled by 2**1074).
    denominator = block.count**2 * scale
    return dict(first=levels[block.start], last=levels[block.stop-1],
                levels=block.stop-block.start,
                prefix_nonnegative=minimum is None or minimum>=0,
                mass_balanced=cumulative==0,
                strongest_prefix_ends_at=peak_level,
                normalized_peak=(peak / denominator if peak and denominator else 0.))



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
