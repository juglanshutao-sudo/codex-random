"""A binary64 spherical Bessel recurrence experiment for real positive arguments."""
from dataclasses import dataclass
import math


@dataclass
class Sweep:
    j0: list
    j1: list
    dual: list
    anchor_share_j0: float
    rescalings: int


def anchors(x):
    """Stable first two orders, with an absolutely convergent small-x series."""
    j0 = math.sin(x) / x
    if x > 0.5:
        return j0, (j0 - math.cos(x)) / x
    term = x / 3
    terms = [term]
    for k in range(1, 32):
        term *= -(x * x) / (2 * k * (2 * k + 3))
        terms.append(term)
        if abs(term) < 2.0**-54 * abs(terms[0]):
            break
    return j0, math.fsum(terms)


def upward(x, n, direct_seed=False):
    a, b = anchors(x)
    if direct_seed:
        b = (a - math.cos(x)) / x
    values = [a, b]
    for k in range(1, n):
        values.append(((2 * k + 1) / x) * values[-1] - values[-2])
    return values[:n + 1]


def downward(x, n, margin):
    """Propagate homogeneous values as mantissas with a shared running exponent."""
    top = max(n + margin, 1)
    b, following = 1.0, 0.0
    exponent = rescalings = 0
    raw = [None] * (max(n, 1) + 1)
    for k in range(top, 0, -1):
        if k < len(raw):
            raw[k] = b, exponent
        previous = ((2 * k + 1) / x) * b - following
        following, b = b, previous
        if max(abs(b), abs(following)) > 2.0**450:
            b, following = math.ldexp(b, -450), math.ldexp(following, -450)
            exponent += 450
            rescalings += 1
    raw[0] = b, exponent
    # The last step may have rescaled both values since raw[1] was saved.
    j0, j1 = anchors(x)
    norm = math.hypot(b, following)
    unit0, unit1 = b / norm, following / norm
    dual_scale = math.fsum([j0 * unit0, j1 * unit1])

    def sequence(scale):
        if scale is None:
            return [None] * (n + 1)
        return [math.ldexp(v / norm * scale, exp - exponent)
                for v, exp in raw[:n + 1]]

    return Sweep(sequence(j0 / unit0 if unit0 else None),
                 sequence(j1 / unit1 if unit1 else None),
                 sequence(dual_scale), unit0**2, rescalings)


def validate(x, n, margin):
    if not math.isfinite(x) or not 1e-12 <= x <= 1000:
        raise ValueError('x must be finite and in [1e-12, 1000]')
    if not 0 <= n <= 512 or not 0 <= margin <= 512:
        raise ValueError('order and margin must be integers in [0, 512]')
