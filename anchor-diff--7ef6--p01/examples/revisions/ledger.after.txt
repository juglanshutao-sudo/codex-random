"""Budgeted scalar root finding with a per-evaluation certificate ledger."""
from fractions import Fraction
from math import inf, isfinite, nextafter

METHODS = ("bisection", "hybrid", "secant")


def exact(x):
    return Fraction.from_float(x)


def upper_float(value):
    """Smallest binary64 at least as large as a nonnegative rational, or None on overflow."""
    try:
        result = float(value)
    except OverflowError:
        return None
    if exact(result) < value:
        result = nextafter(result, inf)
    return result if isfinite(result) else None


def certificate(bracket):
    if bracket is None:
        return None
    lo, hi = (point[0] for point in bracket)
    left, right = exact(lo), exact(hi)
    center = float((left + right) / 2)
    radius = upper_float(max(exact(center) - left, right - exact(center)))
    return dict(lo=lo, hi=hi, midpoint=center, radius=radius, width=upper_float(right-left))


def secant_point(first, second):
    x, fx = map(exact, first)
    y, fy = map(exact, second)
    if fx == fy:
        return None
    try:
        return float((x*fy - y*fx) / (fy-fx))
    except OverflowError:
        return None


def solve(function, lo, hi, *, method="hybrid", tolerance=1e-8, budget=128):
    """Return a JSON-compatible trace. Assumes a continuous real function with truthful signs/zeros."""
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}")
    lo, hi, tolerance = map(float, (lo, hi, tolerance))
    if not all(map(isfinite, (lo, hi, tolerance))) or lo >= hi or tolerance <= 0:
        raise ValueError("endpoints must be finite and ordered; tolerance must be positive and finite")
    if type(budget) is not int or budget < 1:
        raise ValueError("budget must be a positive integer")
    trace = []
    bracket = None
    history = []
    force_midpoint = False
    threshold = exact(tolerance)

    def finish(status):
        return dict(method=method, status=status, calls=len(trace), budget=budget,
                    tolerance=tolerance, certificate=certificate(bracket), trace=trace)

    for i in range(budget):
        if i < 2:
            x, step = (lo, "left") if i == 0 else (hi, "right")
        else:
            left, right = bracket
            if nextafter(left[0], inf) == right[0]:
                return finish("adjacent_floats")
            if method == "secant":
                x = secant_point(*history)
                if x is None:
                    return finish("undefined_secant")
                if x in (history[0][0], history[1][0]):
                    return finish("stalled")
                step = "open_secant"
            else:
                x = None
                step = "midpoint"
                if method == "hybrid" and not force_midpoint:
                    x = secant_point(left, right)
                    step = "bracket_secant"
                if x is None or not left[0] < x < right[0]:
                    if method == "hybrid":
                        step = "midpoint_progress" if force_midpoint else "midpoint_rejected"
                    x = float((exact(left[0]) + exact(right[0])) / 2)
        event = dict(call=i+1, step=step, x=x, fx=None)
        trace.append(event)
        try:
            y = float(function(x))
            if not isfinite(y):
                raise ValueError("nonfinite function value")
        except Exception as exc:
            # An ordinary callback failure is still a charged observation.
            event.update(error=str(exc), error_type=type(exc).__name__, bracket=certificate(bracket))
            return finish("evaluation_error")
        event["fx"] = y
        point = (x, y)
        history = (history + [point])[-2:]
        if y == 0:
            if lo <= x <= hi and (bracket is None or bracket[0][0] <= x <= bracket[1][0]):
                bracket = (point, point)
                event["bracket"] = certificate(bracket)
                return finish("exact")
            event["bracket"] = certificate(bracket)
            return finish("outside_zero")
        if i == 1:
            if (history[0][1] < 0) == (y < 0):
                event["bracket"] = None
                return finish("same_sign")
            bracket = tuple(history)
        elif i >= 2:
            left, right = bracket
            if left[0] < x < right[0]:
                old_width = exact(right[0]) - exact(left[0])
                bracket = (point, right) if (y < 0) == (left[1] < 0) else (left, point)
                width = exact(bracket[1][0]) - exact(bracket[0][0])
                force_midpoint = width * 4 > old_width * 3
        event["bracket"] = certificate(bracket)
        if bracket and exact(bracket[1][0])-exact(bracket[0][0]) <= threshold:
            return finish("width")
    return finish("budget")
