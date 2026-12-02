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


def contact(theta, pitch_radius, first, second, roller):
    """Interior roller offset of a CCW pitch trace, convex curvature positive."""
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    px, py = pitch_radius * cos_t, pitch_radius * sin_t
    dx = first * cos_t - pitch_radius * sin_t
    dy = first * sin_t + pitch_radius * cos_t
    speed = math.hypot(first, pitch_radius)
    # Left normal points inward on a constant-radius dwell.
    curvature = (pitch_radius**2 + 2 * first**2 - pitch_radius * second) / speed**3
    return Contact(px, py, px - roller * dy / speed, py + roller * dx / speed,
                   math.degrees(math.atan2(first, pitch_radius)), curvature,
                   1 - roller * curvature)
