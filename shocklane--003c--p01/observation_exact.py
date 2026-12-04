"""Independent exact cell integrals for the R1 Riemann and constant controls."""
from fractions import Fraction


def averages(n, left, right, origin, time):
    """Integrate a moving discontinuity's piecewise-linear mass primitive."""
    left, right, origin, time = map(Fraction, (left, right, origin, time))
    if n <= 0 or not 0 <= left <= right <= 1 or time < 0:
        raise ValueError("require positive n, nonnegative time and 0 <= left <= right <= 1")
    # Rankine–Hugoniot for f(rho) = rho*(1-rho); constant data have no jump.
    front = origin + (1 - left - right) * time
    width = Fraction(2, n)

    def integral(x):
        return left * x + (right - left) * max(x - front, 0)

    start = integral(-1)
    result = []
    for cell in range(n):
        stop = integral(-1 + (cell + 1) * width)
        result.append(float((stop - start) / width))
        start = stop
    return result


def sensor_index(n, x):
    """Containing left-closed cell; the domain's right endpoint lies in its last cell."""
    x = Fraction(x)
    if n <= 0 or not -1 <= x <= 1:
        raise ValueError("sensor coordinate must lie in [-1,1] on a positive-size grid")
    return min(n - 1, int((x + 1) * n // 2))
