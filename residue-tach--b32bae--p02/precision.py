"""Decimal-input, multiprecision fallback for close branch/boundary comparisons."""
from fractions import Fraction

import mpmath as mp


class Profile:
    def __init__(self, case):
        self.m = mp.mp.clone()
        numbers = [*case["angles"], *case["window"]]
        # The extra digits preserve extremely small legal inputs near stationary points.
        decimal_places = max(len(str(Fraction(str(x)).denominator)) for x in numbers)
        self.m.dps = 75 + 2 * decimal_places
        self.t = [0, case["times"][1] - case["times"][0], 8]
        self.y = [self.m.mpf(str(x)) for x in case["angles"]]

    def slope(self, v):
        m = self.m
        return m.fsum((self.t[j]-self.t[i]) * m.sinpi(2*(self.y[j]-self.y[i]
                      - v*(self.t[j]-self.t[i]))) for i,j in [(0,1),(1,2),(0,2)])

    def sign_at(self, v):
        value = self.slope(self.m.mpf(str(v)))
        if abs(value) <= self.m.eps * 512:
            return 0
        return 1 if value > 0 else -1

    def at(self, v, band=None):
        m = self.m
        v = m.mpf(str(v))
        if band is not None:
            center = (self.y[2]-self.y[0]+band)/8
            v = m.findroot(self.slope, center, solver="newton")
            if abs(v-center) > m.mpf(1)/32:
                # A bracket contains exactly one maximum; always keep that branch.
                v = m.findroot(self.slope, (center-m.mpf(1)/32, center+m.mpf(1)/32),
                               solver="bisect", maxsteps=m.prec+4)
        return v, sum(m.expjpi(2*(y-v*t)) for y,t in zip(self.y,self.t))


def equivalent_bands(case, count):
    """Exact reflection of the observed phase pattern on top of the alias period."""
    y0,y1,y2 = [Fraction(str(y)) for y in case["angles"]]
    a = case["times"][1]-case["times"][0]
    for h in range(count):
        c = (2*(y2-y0)+h)/8
        if (2*(y1-y0)-a*c).denominator == 1:
            return [min(n,(h-n)%count) for n in range(count)]
    return list(range(count))
