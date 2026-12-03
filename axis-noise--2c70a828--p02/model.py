"""Line estimators for paired measurements with constant independent error."""
from dataclasses import dataclass
from math import fsum, hypot, isfinite, sqrt


class UndefinedSlope(ValueError):
    """A geometric direction with no unique finite slope."""

    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status


@dataclass(frozen=True)
class Scatter:
    mx: float
    my: float
    xx: float
    xy: float
    yy: float


def scatter(xs, ys):
    n = len(xs)
    if n < 2 or n != len(ys):
        raise ValueError("need at least two paired observations")
    if not all(isfinite(x) and isfinite(y) for x, y in zip(xs, ys)):
        raise ValueError("all observations must be finite")
    mx, my = fsum(xs)/n, fsum(ys)/n
    dx, dy = [x-mx for x in xs], [y-my for y in ys]
    values = (fsum(x*x for x in dx)/n, fsum(x*y for x,y in zip(dx,dy))/n,
              fsum(y*y for y in dy)/n)
    if not all(map(isfinite, values)):
        raise ValueError("scatter exceeds float range; rescale instrument units")
    return Scatter(mx, my, *values)


def ols(s):
    if s.xx == 0:
        raise ValueError("OLS needs variation in x")
    return s.xy/s.xx


def deming(s, ratio):
    """Slope using lambda=Var(y error)/Var(x error); sign-preserving roots."""
    if not isfinite(ratio) or ratio <= 0:
        raise ValueError("variance ratio must be finite and strictly positive")
    scale = max(s.xx, abs(s.xy), s.yy)
    if scale == 0:
        raise UndefinedSlope("coincident", "slope unidentified: coincident observations")
    xx, xy, yy = s.xx/scale, s.xy/scale, s.yy/scale
    if ratio <= 1:
        diff = yy - ratio*xx
        cross = xy*sqrt(ratio)
    else:
        diff = yy/ratio - xx
        cross = xy/sqrt(ratio)
    if xy == 0:
        if diff > 0:
            raise UndefinedSlope("vertical", "optimal line is vertical; no finite slope")
        if diff == 0:
            raise UndefinedSlope("isotropic", "slope unidentified: all directions minimize loss")
        return 0.0
    radius = hypot(diff, 2*cross)
    # Select the root along the major direction. Use its conjugate when
    # subtracting nearly equal numbers would erase the slope.
    if diff >= 0:
        b = (0.5*(radius+diff))/xy
        if ratio > 1:
            b *= ratio
    else:
        b = xy/(0.5*(radius-diff))
        if ratio <= 1:
            b *= ratio
    if not isfinite(b):
        raise ValueError("slope exceeds float range; rescale instrument units")
    return b
