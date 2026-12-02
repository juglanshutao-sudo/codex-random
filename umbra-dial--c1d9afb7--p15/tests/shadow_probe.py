"""Independent 3D ray/ground intersection in an east/north/up frame."""
from math import cos, sin, radians, degrees, atan2, hypot
import json


def shadow(lat, hour, dec):
    phi, h, d = map(radians, [lat, 15 * (hour - 12), dec])
    pole = 1 if lat > 0 else -1
    sun = (-cos(d) * sin(h),
           cos(phi) * sin(d) - sin(phi) * cos(d) * cos(h),
           sin(phi) * sin(d) + cos(phi) * cos(d) * cos(h))
    if sun[2] <= 1e-8:
        return None
    tip = (0, pole * cos(phi), abs(sin(phi)))
    distance = tip[2] / sun[2]
    east = tip[0] - distance * sun[0]
    north = tip[1] - distance * sun[1]
    length = hypot(east, north)
    return pole * east / length, -pole * north / length


if __name__ == "__main__":
    for latitude in [38, -38]:
        for hour in [7, 9, 12, 15, 17]:
            print(json.dumps(dict(latitude=latitude, hour=hour,
                degrees_from_pole=[round(degrees(atan2(x, -y)), 6)
                for x,y in [shadow(latitude, hour, d) for d in [-8, 0, 8]]])))
