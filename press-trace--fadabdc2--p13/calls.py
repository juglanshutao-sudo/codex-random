"""Exact authored calls and measured travel for one performer."""
from decimal import Decimal, localcontext
from fractions import Fraction
from math import hypot

from blocking import tracks


def exact_decimal(n):
    """Expand an authored finite decimal exactly, without exponent notation."""
    n = Fraction(n)
    d = n.denominator
    for factor in (2, 5):
        while d % factor == 0:
            d //= factor
    if d != 1:
        raise ValueError("a finite decimal is required")
    with localcontext() as ctx:
        ctx.prec = len(str(abs(n.numerator))) + n.denominator.bit_length() + 2
        s = format(Decimal(n.numerator) / Decimal(n.denominator), "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def display_witness(t, begin, end):
    t = Fraction(t)
    try:
        value = exact_decimal(t)
        if len(value) <= 19:
            return value
    except ValueError:
        pass
    with localcontext() as ctx:
        ctx.prec = 40
        value = Decimal(t.numerator) / Decimal(t.denominator)
        # Nine digits can be present in an authored count. Preserve three
        # further decimal places for witnesses inside such short intervals.
        rounded = format(value, ".12f").rstrip("0").rstrip(".")
        for boundary, sign in ((begin, "+"), (end, "−")):
            if Fraction(rounded) == boundary and t != boundary:
                delta = abs(t - boundary)
                amount = Decimal(delta.numerator) / Decimal(delta.denominator)
                return f"{exact_decimal(boundary)} {sign} ≈{amount:.4g}"
        return f"≈{rounded}"


def route_calls(score, name):
    if name not in score.cast:
        raise ValueError(f"unknown performer {name!r}")
    first = score.pictures[0]
    stops = [(first.count, first.positions[name], "Start", first.name)]
    for start, end in zip(score.pictures, score.pictures[1:]):
        path = tracks(start, end)[name]
        for count, point in path[1:-1]:
            stops.append((count, point, "Waymark", end.name))
        stops.append((end.count, end.positions[name], "Land", end.name))
    rows = []
    prev = None
    for count, (x,y), kind, picture in stops:
        travel = "Set"
        pace = None
        if prev:
            last, (xx, yy) = prev
            dx, dy = x-xx, y-yy
            directions = []
            if dy:
                directions.append("Upstage" if dy > 0 else "Downstage")
            if dx:
                directions.append("Right" if dx > 0 else "Left")
            travel = " / ".join(directions) or "Hold"
            pace = hypot(dx,dy)/float(count-last)
        rows.append({"performer": name, "count": exact_decimal(count),
                     "x_m": exact_decimal(x), "y_m": exact_decimal(y),
                     "cue": kind, "picture": picture, "travel": travel,
                     "metres_per_count": pace})
        prev = (count, (x, y))
    return rows
