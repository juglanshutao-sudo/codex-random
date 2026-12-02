"""Finite birth–death boundary problems in rational and floating arithmetic."""
from fractions import Fraction
from math import isfinite, lcm

ZERO = Fraction(0)
ONE = Fraction(1)


def transitions(spec):
    width, start = spec["width"], spec["start"]
    if type(width) is not int or type(start) is not int or not 0 < start < width:
        raise ValueError("start must be an integer strictly inside integer width")
    up = spec["up"]
    probabilities = up if isinstance(up, list) else [up] * (width - 1)
    if len(probabilities) != width - 1:
        raise ValueError("supply one up probability per interior state")
    hold = Fraction(str(spec.get("hold", 0)))
    if not 0 <= hold < 1:
        raise ValueError("hold must lie in [0,1)")
    embedded = [Fraction(str(value)) for value in probabilities]
    if any(not 0 < probability < 1 for probability in embedded):
        raise ValueError("each embedded up probability must lie in (0,1)")
    right = [(1 - hold) * value for value in embedded]
    left = [(1 - hold) * (1 - value) for value in embedded]
    return left, right


def integer_thresholds(down, up):
    """Integer ticket count, first upward ticket and first holding ticket."""
    denominator = lcm(down.denominator, up.denominator)
    return denominator, int(down * denominator), int((down + up) * denominator)


def rational_bvp(left, right, forcing, upper):
    """Solve by expressing every first difference as A_i*d1+B_i."""
    coefficients = [ONE]
    offsets = [ZERO]
    for down, up, value in zip(left, right, forcing):
        coefficients.append(down * coefficients[-1] / up)
        offsets.append((down * offsets[-1] - value) / up)
    first = (upper - sum(offsets)) / sum(coefficients)
    profile = [ZERO]
    for slope, offset in zip(coefficients, offsets):
        profile.append(profile[-1] + slope * first + offset)
    return profile


def matrix_bvp(left, right, forcing, upper):
    """Tridiagonal elimination of (I-Q)v=f+R*v_boundary."""
    down = list(map(float, left))
    up = list(map(float, right))
    diagonal = [p + q for p, q in zip(up, down)]
    rhs = list(map(float, forcing))
    rhs[-1] += up[-1] * upper
    for i in range(1, len(rhs)):
        factor = down[i] / diagonal[i - 1]
        diagonal[i] -= factor * up[i - 1]
        rhs[i] += factor * rhs[i - 1]
    x = [0.0] * len(rhs)
    x[-1] = rhs[-1] / diagonal[-1]
    for i in reversed(range(len(rhs) - 1)):
        x[i] = (rhs[i] + up[i] * x[i + 1]) / diagonal[i]
    if not all(isfinite(value) for value in x):
        raise ArithmeticError("floating matrix solve exceeded numeric range")
    return [0.0, *x, float(upper)]


def profiles(left, right, solve):
    length = len(left)
    u = solve(left, right, [ZERO] * length, ONE)
    t = solve(left, right, [ONE] * length, ZERO)
    joint = solve(left, right, u[1:-1], ZERO)
    # Conditional times are undefined at the lower endpoint, where u=0.
    conditional = [None] + [m / p for m, p in zip(joint[1:], u[1:])]
    return u, t, conditional
