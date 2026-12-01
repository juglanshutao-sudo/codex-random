"""Numerically independent arbitrary precision bracket solve and error metrics."""
import math
import mpmath as mp
from solver import coordinates, residual


def exact(x):
    numerator, denominator = x.as_integer_ratio()
    return mp.mpf(numerator) / denominator


def reference(e, M, digits=90):
    # Multiprecision direct sine, with no Taylor polynomial or binary64 Newton.
    with mp.workdps(digits):
        ecc, mean = exact(e), abs(exact(M))
        if mean == 0 or ecc == 0:
            return exact(M)
        lo, hi = mean, min(mp.pi, mean / (1 - ecc))
        for _ in range(5 * digits + 60):
            mid = (lo + hi) / 2
            if mid == lo or mid == hi:
                break
            value = mid - ecc * mp.sin(mid) - mean
            if value < 0:
                lo = mid
            elif value > 0:
                hi = mid
            else:
                lo = hi = mid
                break
        return mp.sign(M) * ((lo + hi) / 2)


def metrics(e, M, E, ref):
    with mp.workdps(90):
        ecc, mean, Eout = exact(e), exact(M), exact(E)
        tx = mp.cos(ref) - ecc
        ty = mp.sqrt(1 - ecc ** 2) * mp.sin(ref)
        x, y = coordinates(e, E)
        xf, yf = exact(x), exact(y)
        # Compare the reported direction and the reference with wrapped angle.
        nu = math.atan2(y, x)
        wrapped = mp.atan2(mp.sin(exact(nu) - mp.atan2(ty, tx)),
                           mp.cos(exact(nu) - mp.atan2(ty, tx)))
        return dict(float_residual=abs(residual(E, e, M)),
                    ref_residual=float(abs(Eout - ecc * mp.sin(Eout) - mean)),
                    E_error=float(abs(Eout - ref)), true_anomaly=nu,
                    angle_error=float(abs(wrapped)), x=x, y=y,
                    position_error=float(mp.hypot(xf - tx, yf - ty)))
