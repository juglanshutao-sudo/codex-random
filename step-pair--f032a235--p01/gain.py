"""Finite-terminal maximum of physical energy over all nonzero initial directions."""
from dataclasses import dataclass
from fractions import Fraction
from math import asin, asinh, cos, exp, hypot, log, sin, sinh, sqrt

from model import floquet

LOG_TWO = log(2.)


def log_sinh(x):
    if x < 20:
        return log(sinh(x))
    return x - LOG_TWO  # The omitted correction has magnitude below 5e-18.


@dataclass(frozen=True)
class EnergyEnvelope:
    half_trace: Fraction
    shear: float
    growth: float

    @classmethod
    def from_steps(cls, u: Fraction, w: Fraction):
        c, _, growth, _ = floquet(u, w)
        diag_diff = u*w*(u*u-w*w)/4
        off_sum = ((1-u*u/2)*w**3 + (1-w*w/2)*u**3)/4
        return cls(c, hypot(float(diag_diff), float(off_sum)), growth)

    def log_gain(self, n: int):
        if type(n) is not int or n < 0:
            raise ValueError("n must be a nonnegative integer")
        if n == 0 or self.shear == 0:
            return 0.
        c = abs(self.half_trace)
        if c > 1 and self.growth > 0:
            log_u = log_sinh(n*self.growth) - log_sinh(self.growth)
        elif c >= 1:
            log_u = log(n)
        else:
            # Represent special rational phases exactly over their integer period.
            if (c == 0 and n % 2 == 0) or (c == Fraction(1, 2) and n % 3 == 0):
                return 0.
            if c < Fraction(1, 2):
                # theta = pi/2 - alpha; avoid subtracting nearly equal angles.
                alpha = asin(float(c))
                numerator = abs(cos(n*alpha) if n % 2 else sin(n*alpha))
                denominator = cos(alpha)
            else:
                theta = 2*asin(sqrt(float((1-c)/2)))
                if theta == 0:  # n*theta is negligible on the CLI horizon.
                    return 2*asinh(.5*self.shear*n)
                numerator, denominator = abs(sin(n*theta)), sin(theta)
            if numerator == 0:
                return 0.
            log_u = log(numerator) - log(denominator)
        log_arg = log(self.shear) - LOG_TWO + log_u
        return 2*(log_arg+LOG_TWO) if log_arg > 20 else 2*asinh(exp(log_arg))
