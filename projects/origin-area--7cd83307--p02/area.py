"""Signed polygon area and exact drift accounting for bounded planar inputs."""
from fractions import Fraction as Q
import math

METHODS = ("raw", "compensated", "translated", "translated_fsum", "neighbor", "local_input")


def edges(points):
    return zip(points, points[1:] + points[:1])


def cross_terms(points):
    return (x * v - u * y for (x, y), (u, v) in edges(points))


def exact_original(points):
    return sum(cross_terms(points), Q(0)) / 2


def centered(points):
    x0, y0 = points[0]
    return [(x - x0, y - y0) for x, y in points]


def exact_stored(points):
    """Independent fan triangulation over exact binary64 coordinate ratios."""
    converted = [(Q.from_float(x), Q.from_float(y)) for x, y in points]
    fan = centered(converted)
    return sum((a * d - b * c for (a, b), (c, d) in zip(fan[1:], fan[2:])), Q(0)) / 2


def sequential(terms):
    # Built-in sum(float) changed in Python 3.12. Explicit additions fix the baseline.
    total = 0.0
    for term in terms:
        total += term
    return total


def compensated(terms):
    """Neumaier compensation on edge terms after both products have rounded."""
    total = correction = 0.0
    for term in terms:
        updated = total + term
        if abs(total) >= abs(term):
            correction += (total - updated) + term
        else:
            correction += (term - updated) + total
        total = updated
    return total + correction


def neighboring(points):
    x0 = points[0][0]
    n = len(points)
    terms = ((x - x0) * (points[(i+1) % n][1] - points[i-1][1])
             for i, (x, _) in enumerate(points))
    return sequential(terms) / 2


def estimate(method, points):
    if method == "neighbor":
        return neighboring(points)
    if method in {"translated", "translated_fsum"}:
        points = centered(points)
    add = {"raw": sequential, "compensated": compensated, "translated": sequential,
           "translated_fsum": math.fsum, "local_input": math.fsum}[method]
    return add(cross_terms(points)) / 2


def sign(x):
    return int(x > 0) - int(x < 0)


def inspect_ring(ring):
    """One record per method. All finite drift fields are exact rational numbers."""
    if len(ring) < 3:
        raise ValueError("supply at least three vertex records")
    origin = exact_original(ring)
    frames = {}
    for frame, points in (("world", ring), ("local", centered(ring))):
        try:
            floats = [(float(x), float(y)) for x, y in points]
        except OverflowError:
            frames[frame] = (None, None)
        else:
            frames[frame] = floats, exact_stored(floats)

    for method in METHODS:
        frame = "local" if method == "local_input" else "world"
        points, stored = frames[frame]
        row = dict(method=method, frame=frame, original_area=origin, stored_area=stored,
                   estimate_hex=None, input_drift=None, arithmetic_drift=None, total_drift=None,
                   input_fail=None, arithmetic_fail=None, total_fail=None, sign_match=None, status="ok")
        if points is None:
            row["status"] = "coordinate_overflow"
            yield row
            continue
        row["input_drift"] = stored - origin
        threshold = abs(origin) / 100
        if origin:
            row["input_fail"] = int(abs(stored - origin) >= threshold)
        try:
            value = estimate(method, points)
        except (OverflowError, ValueError):
            value = math.nan
        if not math.isfinite(value):
            row["status"] = "arithmetic_overflow"
            yield row
            continue
        answer = Q.from_float(value)
        row.update(estimate_hex=value.hex(), arithmetic_drift=answer-stored,
                   total_drift=answer-origin, sign_match=int(sign(answer) == sign(origin)))
        if origin:
            row.update(arithmetic_fail=int(abs(answer-stored) >= threshold),
                       total_fail=int(abs(answer-origin) >= threshold))
        yield row
