"""Decimal-input, multiprecision fallback for close branch/boundary comparisons."""
from collections import Counter
from fractions import Fraction
from math import lcm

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

def known_speed(case, band, kind, speed):
    """All boundaries are rational. At bracket centers the slope is (a-b) sin(first)."""
    if kind != "interior":
        return Fraction(str(speed))
    a = case["times"][1]-case["times"][0]
    y0,y1,y2 = (Fraction(str(y)) for y in case["angles"])
    center = (y2-y0+band)/8
    if a == 4 or (2*(y1-y0-a*center)).denominator == 1:
        return center
    return None


def _prime_power_basis(power, prime, exponent):
    """Expansion of a root of unity in the power basis of a prime-power cyclotomic field."""
    if power == 1:
        return [(0,1)]
    stride = power//prime
    exponent %= power
    block, offset = divmod(exponent,stride)
    if block < prime-1:
        return [(exponent,1)]
    # 1 + X^stride + ... + X^((p-1)*stride) vanishes at the chosen root.
    return [(offset+i*stride,-1) for i in range(prime-1)]


def exact_scores(case, speeds):
    """Canonical integer coordinates of |S(v)|²−3 at specified rational speeds."""
    y = [Fraction(str(x)) for x in case["angles"]]
    t = case["times"]
    phases = {key: [y[j]-y[i]-(t[j]-t[i])*v for i,j in [(0,1),(1,2),(0,2)]]
              for key,v in speeds.items()}
    order = lcm(*(f.denominator for terms in phases.values() for f in terms))
    order2 = order & -order
    order5 = order//order2
    # Finite-decimal inputs and division by eight introduce only factors 2 and 5.
    factor2 = pow(order5,-1,order2) if order2 > 1 else 0
    factor5 = pow(order2,-1,order5) if order5 > 1 else 0
    signatures = {}
    for key,terms in phases.items():
        basis = Counter()
        for phase in terms:
            k = phase.numerator * (order//phase.denominator)
            for exponent in (k,-k):
                binary = _prime_power_basis(order2,2,exponent*factor2)
                quinary = _prime_power_basis(order5,5,exponent*factor5)
                for i,ci in binary:
                    for j,cj in quinary:
                        basis[i,j] += ci*cj
        signatures[key] = tuple(sorted((i,j,n) for (i,j),n in basis.items() if n))
    return signatures
