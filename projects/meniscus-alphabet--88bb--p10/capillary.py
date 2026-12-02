"""Static cylindrical-tube pressure balance. All outputs are millimetres."""
from math import cos, radians, sqrt


def rise_mm(radius_mm, angle_deg, tension, density, gravity):
    cosine = 0.0 if angle_deg == 90 else cos(radians(angle_deg))
    return 2 * tension * cosine * 1_000_000 / (density * gravity * radius_mm)


def sag_mm(radius_mm, angle_deg, u):
    """Height above the centre of a circular meniscus, -1 <= x/r <= 1."""
    cosine = 0.0 if angle_deg == 90 else cos(radians(angle_deg))
    return radius_mm * cosine * u * u / (1 + sqrt(max(0, 1 - (cosine * u) ** 2)))
