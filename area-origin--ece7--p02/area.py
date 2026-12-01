"""Signed areas for planar rings. Reference values remain exact fractions."""
from fractions import Fraction
from math import fsum, isfinite


def edge_terms(points):
    """Cross each vertex with its successor, closing the last edge."""
    for i, (x, y) in enumerate(points):
        next_x, next_y = points[(i + 1) % len(points)]
        yield x * next_y - next_x * y


def exact_fan(points):
    """Integrate oriented triangles around vertex 0 in rational arithmetic."""
    x0, y0 = points[0]
    twice = 0
    for (xa, ya), (xb, yb) in zip(points[1:], points[2:]):
        twice += (xa - x0) * (yb - y0) - (xb - x0) * (ya - y0)
    return Fraction(twice, 2)


def left_fold(values):
    total = 0.0
    for value in values:
        total += value
    return total


def measure(points, offset):
    """Translate exact vertices first, then evaluate four binary64 methods."""
    if len(points) < 3:
        raise ValueError("至少需要三个顶点")
    translated = [(x + offset, y + offset) for x, y in points]
    ideal = Fraction(sum(edge_terms(translated)), 2)
    floats = [(float(x), float(y)) for x, y in translated]
    represented = exact_fan([(Fraction(x), Fraction(y)) for x, y in floats])
    x0, y0 = floats[0]
    local = [(x - x0, y - y0) for x, y in floats]
    for origin, ring in (("world", floats), ("local", local)):
        # Keep outcomes independent: overflow of a determinant in global
        # coordinates must not mask representable local-coordinate results.
        finite_origin = all(isfinite(v) for point in ring for v in point)
        local_exact = exact_fan([(Fraction(x), Fraction(y)) for x, y in ring]) if finite_origin else None
        terms = list(edge_terms(ring)) if finite_origin else []
        finite_edges = finite_origin and all(isfinite(term) for term in terms)
        rounded_edge_area = sum(map(Fraction, terms), Fraction()) / 2 if finite_edges else None
        for summation, accumulate in (("plain", left_fold), ("fsum", fsum)):
            status = "ok"
            twice_area = None
            if not finite_origin:
                status = "origin_overflow"
            elif not finite_edges:
                status = "determinant_overflow"
            else:
                try:
                    raw = accumulate(terms)
                    if isfinite(raw):
                        twice_area = Fraction(raw)
                    else:
                        status = "summation_overflow"
                except (ValueError, OverflowError):
                    status = "summation_overflow"
            result = Fraction(float(twice_area) * 0.5) if twice_area is not None else None
            yield {
                "method": f"{origin}_{summation}",
                "status": status,
                "vertices": len(points),
                "distinct_read": len(set(floats)),
                "ideal_m2": ideal,
                "represented_m2": represented,
                "returned_m2": result,
                "input_delta_m2": represented - ideal,
                "origin_delta_m2": local_exact - represented if finite_origin else None,
                "determinant_delta_m2": rounded_edge_area - local_exact if finite_edges else None,
                "summation_delta_m2": twice_area / 2 - rounded_edge_area if twice_area is not None else None,
                "halving_delta_m2": result - twice_area / 2 if result is not None else None,
                "arithmetic_delta_m2": result - represented if result is not None else None,
                "total_delta_m2": result - ideal if result is not None else None,
            }
