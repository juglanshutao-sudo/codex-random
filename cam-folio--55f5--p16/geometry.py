"""Cam-fixed Cartesian geometry. Positive driver angle is clockwise, in radians."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Contact:
    pitch_x: float
    pitch_y: float
    cam_x: float
    cam_y: float
    pressure_deg: float
    curvature: float
    offset_factor: float


def contact(theta, pitch_radius, first, second, roller, *, surface_radius=None):
    """Interior normal offset. Supply base + lift to retain very small differences."""
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    px, py = pitch_radius * cos_t, pitch_radius * sin_t
    if surface_radius is None:
        surface_radius = pitch_radius - roller
    if first == 0 and second == 0:
        return Contact(px, py, surface_radius*cos_t, surface_radius*sin_t, 0.,
                       1/pitch_radius, surface_radius/pitch_radius)
    speed = math.hypot(first, pitch_radius)
    radial, transverse = pitch_radius / speed, first / speed
    # speed - r = v² / (speed+r); stable even at very small pressure angles.
    speed_excess = first * (first / (speed + pitch_radius))
    surface_along_radial = surface_radius + roller * (speed_excess / speed)
    surface_along_transverse = roller * transverse
    correction = math.fsum((transverse**2, -radial*(second/speed)))
    curvature = (1 + correction) / speed
    factor = math.fsum((surface_radius/speed, speed_excess/speed, -(roller/speed)*correction))
    return Contact(px, py, surface_along_radial*cos_t - surface_along_transverse*sin_t,
                   surface_along_radial*sin_t + surface_along_transverse*cos_t,
                   math.degrees(math.atan2(first, pitch_radius)), curvature, factor)
