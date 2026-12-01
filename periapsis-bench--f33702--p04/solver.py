"""Binary64 elliptic Kepler solvers, with a common stable equation."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Result:
    E: float
    evaluations: int
    bisections: int
    status: str


def residual(E, e, M):
    """Small-angle Taylor expansion avoids subtracting E and sin(E)."""
    if abs(E) >= 0.5:
        return math.fsum((E, -e * math.sin(E), -M))
    z = E * E
    tail = 1.0 / math.factorial(19)
    for n in (17, 15, 13, 11, 9, 7, 5, 3):
        tail = 1.0 / math.factorial(n) - z * tail
    return math.fsum(((1.0 - e) * E, e * (E * z) * tail, -M))


def cubic_seed(e, M):
    """Positive root of δx+ex³/6=M via the hyperbolic triple-angle identity."""
    delta = 1.0 - e
    linear = M / delta
    if e == 0:
        return linear
    inv_scale = math.sqrt(e / (2 * delta))
    t = 1.5 * linear * inv_scale
    if t < 1e-8:
        # The cubic correction relative to the linear root is < 1.5e-17.
        return linear
    return (2.0 / inv_scale) * math.sinh(math.asinh(t) / 3.0)


def solve(e, M, method="cubic", *, tolerance=1e-14, limit=64):
    if not (math.isfinite(e) and 0 <= e < 1 and math.isfinite(M) and abs(M) <= math.pi):
        raise ValueError("require finite 0 <= e < 1 and |M| <= pi radians")
    if method not in ("mean", "cubic", "bisect", "loose", "tight"):
        raise ValueError("unknown solver")
    if not math.isfinite(tolerance) or tolerance <= 0 or limit < 1:
        raise ValueError("require positive tolerance and iteration limit")
    if e == 0 or M == 0:
        return Result(M, 0, 0, "analytic")
    magnitude = abs(M)
    delta = 1.0 - e
    if method != "loose" and magnitude < 2.0 ** -970:
        # E ≤ M/δ < 2^-917 since δ ≥ 2^-53. The relative cubic contribution
        # is ≤ E²/(6δ) < 2^-1781, far below a binary64 ulp.
        return Result(M / delta, 0, 0, "linear_limit")
    # The root lies between M and min(π, M/δ) for 0 ≤ M ≤ π.
    # Round upper endpoints outward so the enclosing float cannot round inward.
    lo = magnitude
    hi = math.nextafter(min(math.pi, magnitude / (1.0 - e)), math.inf)
    if method == "tight" and magnitude < e:
        # E - sin(E) ≥ 2E³/(3π²). The coefficient 16 > 3π²/2 gives
        # a conservative upper bound and room for binary rounding.
        cubic_upper = (16.0 * (magnitude / e)) ** (1.0 / 3.0)
        hi = min(hi, math.nextafter(cubic_upper, math.inf))
    if method in ("bisect", "tight"):
        x = lo + (hi - lo) / 2
    elif method == "cubic":
        x = min(hi, max(lo, cubic_seed(e, magnitude)))
    else:
        x = lo
    # Updates below use rounded residual signs. Only the initial mathematical
    # bounds are derived analytically; adjacent endpoints can miss the root.
    bisections = 0
    status = "limit"
    for count in range(1, limit + 1):
        value = residual(x, e, magnitude)
        if method == "loose" and abs(value) <= tolerance:
            status = "residual"
            break
        if value == 0:
            status = "float_zero"
            break
        if value < 0:
            lo = x
        else:
            hi = x
        if math.nextafter(lo, math.inf) >= hi:
            status = "adjacent"
            break
        if method not in ("bisect", "tight"):
            slope = (1 - e) + 2 * e * math.sin(x / 2) ** 2
            nxt = x - value / slope
            if nxt == x:
                status = "unchanged"
                break
            if lo < nxt < hi:
                if count < limit:
                    x = nxt
                continue
        if count < limit:
            x = lo + (hi - lo) / 2
            bisections += 1
    return Result(math.copysign(x, M), count, bisections, status)


def coordinates(e, E):
    """Focus-centred orbit-plane coordinates, in units of semimajor axis."""
    return (1 - e) - 2 * math.sin(E / 2) ** 2, math.sqrt((1 - e) * (1 + e)) * math.sin(E)
