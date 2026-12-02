"""Sun directions and intersections for one vertical pane and one horizontal canopy."""
from dataclasses import dataclass
from datetime import datetime, timezone
from math import atan2, cos, degrees, hypot, radians, sin


def solar_position(instant, latitude, longitude):
    """Geometric altitude and azimuth clockwise from north; USNO low-order solar orbit."""
    if instant.utcoffset() is None:
        raise ValueError("instant requires an explicit UTC offset")
    days = (instant - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 86400
    anomaly = radians((357.529 + .98560028 * days) % 360)
    mean_long = (280.459 + .98564736 * days) % 360
    ecliptic = radians(mean_long + 1.915 * sin(anomaly) + .020 * sin(2 * anomaly))
    obliquity = radians(23.439 - .00000036 * days)
    ra = degrees(atan2(cos(obliquity) * sin(ecliptic), cos(ecliptic)))
    dec_sin = sin(obliquity) * sin(ecliptic)
    dec_cos = (1 - dec_sin**2)**.5
    # Mean sidereal angle. We omit nutation and topocentric parallax.
    hour = radians((280.46061837 + 360.98564736629 * days + longitude - ra) % 360)
    lat = radians(latitude)
    east = -dec_cos * sin(hour)
    north = dec_sin * cos(lat) - dec_cos * cos(hour) * sin(lat)
    up = dec_sin * sin(lat) + dec_cos * cos(hour) * cos(lat)
    return degrees(atan2(up, hypot(east, north))), degrees(atan2(east, north)) % 360


@dataclass(frozen=True)
class Geometry:
    width_m: float
    height_m: float
    gap_m: float
    depth_m: float
    overhang_width_m: float
    center_offset_m: float
    facade_azimuth_deg: float

    @property
    def left(self):
        return (self.width_m - self.overhang_width_m) / 2 + self.center_offset_m

    @property
    def top(self):
        return self.height_m + self.gap_m


def clip(poly, a, b, c):
    """Intersect a convex polygon with the half plane a*x + b*z + c >= 0."""
    if not poly:
        return []
    result = []
    prev = poly[-1]
    previous = a * prev[0] + b * prev[1] + c
    for point in poly:
        current = a * point[0] + b * point[1] + c
        if (current >= 0) != (previous >= 0):
            t = previous / (previous - current)
            result.append(tuple(p + t * (q - p) for p, q in zip(prev, point)))
        if current >= 0:
            result.append(point)
        prev, previous = point, current
    return result


@dataclass(frozen=True)
class Exposure:
    state: str
    shaded: float
    sunlit: float
    polygon: list
    profile_drop: float | None


def exposure(g, altitude, azimuth):
    area = g.width_m * g.height_m
    if altitude <= 0:
        return Exposure("night", 0, 0, [], None)
    rel = radians(azimuth - g.facade_azimuth_deg)
    up = sin(radians(altitude))
    normal = cos(radians(altitude)) * cos(rel)
    if normal <= 1e-12:
        return Exposure("back_or_parallel", 0, 0, [], None)
    side = cos(radians(altitude)) * sin(rel)
    drop = g.depth_m * up / normal
    window = [(0, 0), (g.width_m, 0), (g.width_m, g.height_m), (0, g.height_m)]
    # A point (x,z) is occluded if its ray intersects the ledge footprint
    # at height top. Multiply the inequalities by up; avoid dividing by
    # a vanishing solar altitude or projecting a remote corner near grazing.
    shadow = clip(window, 0, normal, g.depth_m * up - normal * g.top)
    shadow = clip(shadow, up, -side, side * g.top - up * g.left)
    right = g.left + g.overhang_width_m
    shadow = clip(shadow, -up, side, up * right - side * g.top)
    twice = sum(x * zz - xx * z for (x, z), (xx, zz) in zip(shadow, shadow[1:] + shadow[:1]))
    shaded = min(area, abs(twice) / 2)
    if shaded < area * 1e-12:
        return Exposure("clear", 0, area, [], drop)
    if area - shaded < area * 1e-12:
        return Exposure("full_shade", area, 0, window, drop)
    return Exposure("partial", shaded, area - shaded, shadow, drop)
