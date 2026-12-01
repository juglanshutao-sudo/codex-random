"""Conventional J-bend wheel geometry, dimensions in millimetres."""

import math


def length(erd, pcd, distance, holes, crosses, bore):
    radius, flange = erd / 2, pcd / 2
    theta = math.tau * crosses / (holes / 2)
    # The half-angle form avoids subtracting large, nearly equal squares.
    chord = math.hypot(radius - flange, 2 * math.sqrt(radius * flange) * math.sin(theta / 2))
    return math.hypot(chord, distance) - bore / 2


def interval(erd, pcd, distance, holes, crosses, bore):
    """Exact box extrema for positive distances and min(ERD) > max(PCD)."""
    theta = math.tau * crosses / (holes / 2)
    # R > r makes length increasing in R. In r its square is a convex quadratic.
    pcd_at_min = max(pcd[0], min(pcd[1], erd[0] * math.cos(theta)))
    minimum = length(erd[0], pcd_at_min, distance[0], holes, crosses, bore[1])
    maximum = max(length(erd[1], p, distance[1], holes, crosses, bore[0]) for p in pcd)
    return minimum, maximum
