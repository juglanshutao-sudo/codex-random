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
        # Subtracting the chosen origin may itself round when signs differ.
        local_exact = exact_fan([(Fraction(x), Fraction(y)) for x, y in ring])
        terms = list(edge_terms(ring))
        if not all(isfinite(term) for term in terms):
            raise ValueError("浮点边行列式超出有限数范围")
        rounded_edge_area = sum(map(Fraction, terms), Fraction()) / 2
        for summation, accumulate in (("plain", left_fold), ("fsum", fsum)):
            twice_area = accumulate(terms)
            value = twice_area * 0.5
            if not isfinite(value):
                raise ValueError("浮点边项、累加结果或面积超出有限数范围")
            result = Fraction(value)
            yield {
                "method": f"{origin}_{summation}",
                "vertices": len(points),
                "distinct_read": len(set(floats)),
                "ideal_m2": ideal,
                "represented_m2": represented,
                "returned_m2": result,
                "input_delta_m2": represented - ideal,
                "origin_delta_m2": local_exact - represented,
                "determinant_delta_m2": rounded_edge_area - local_exact,
                "summation_delta_m2": Fraction(twice_area) / 2 - rounded_edge_area,
                "halving_delta_m2": result - Fraction(twice_area) / 2,
                "arithmetic_delta_m2": result - represented,
                "total_delta_m2": result - ideal,
            }
