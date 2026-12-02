"""Numerically independent arbitrary precision bracket solve and error metrics."""
import math
import mpmath as mp
from solver import coordinates, residual


def exact(x):
    numerator, denominator = x.as_integer_ratio()
    return mp.mpf(numerator) / denominator


def residual_sign_audit(e, M, E):
    """Compare the update-direction sign for exactly represented inputs."""
    if not (math.isfinite(e) and 0 <= e < 1 and
            math.isfinite(M) and abs(M) <= math.pi and
            math.isfinite(E) and abs(E) <= math.pi):
        raise ValueError("require 0 <= e < 1 and finite |M|, |E| <= pi")
    # Allow for cancellation of the entire linear term in the subnormal regime.
    digits = 110 + (int(max(0, -2 * math.log10(abs(E)))) if E else 0)
    with mp.workdps(digits):
        trial = exact(E)
        reference_value = trial - exact(e) * mp.sin(trial) - exact(M)
        value = residual(E, e, M)
        return dict(e_hex=e.hex(), M_hex=M.hex(), E_hex=E.hex(),
                    binary64_residual=value, reference_digits=digits,
                    reference_residual=mp.nstr(reference_value, 25),
                    same_sign=bool(mp.sign(value) == mp.sign(reference_value)))


def working_digits(M, minimum=90):
    # The first nonlinear correction can be O(M**3). Relative to an O(M)
    # root, distinguishing it from the linear solution costs ~2 log10(1/M).
    return minimum + (max(0, math.ceil(-2 * math.log10(abs(M)))) if M else 0)


def reference(e, M, digits=90):
    # Multiprecision direct sine, with no Taylor polynomial or binary64 Newton.
    digits = working_digits(M, digits)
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
    with mp.workdps(working_digits(M)):
        ecc, mean, Eout = exact(e), exact(M), exact(E)
        tx = mp.cos(ref) - ecc
        ty = mp.sqrt(1 - ecc ** 2) * mp.sin(ref)
        x, y = coordinates(e, E)
        xf, yf = exact(x), exact(y)
        # Compare the reported direction and the reference with wrapped angle.
        nu = math.atan2(y, x)
        wrapped = mp.atan2(mp.sin(exact(nu) - mp.atan2(ty, tx)),
                           mp.cos(exact(nu) - mp.atan2(ty, tx)))
        residual_mp = abs(Eout - ecc * mp.sin(Eout) - mean)
        if residual_mp == 0 and 0 < abs(Eout) < 1 and ecc:
            # A linear-limit solution can cancel exactly at 90 digits although
            # its cubic correction remains measurable with extra precision.
            digits = 120 + int(-2 * mp.log10(abs(Eout)))
            with mp.workdps(digits):
                residual_mp = abs(Eout - ecc * mp.sin(Eout) - mean)
        position_mp = mp.hypot(xf - tx, yf - ty)
        return dict(float_residual=abs(residual(E, e, M)),
                    ref_residual=float(residual_mp),
                    ref_residual_decimal=mp.nstr(residual_mp, 19),
                    E_error=float(abs(Eout - ref)),
                    E_error_decimal=mp.nstr(abs(Eout - ref), 19), true_anomaly=nu,
                    angle_error=float(abs(wrapped)), x=x, y=y,
                    position_error=float(position_mp),
                    position_error_over_radius=float(position_mp / mp.hypot(tx, ty)))
