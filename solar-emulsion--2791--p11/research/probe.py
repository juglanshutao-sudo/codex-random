"""V0. A flat equinox panorama at three temporal resolutions."""
import math
import json


def run(step):
    # Deliberately simplified baseline: declination = 0, mean solar time.
    angle = lambda t: math.radians((t - 720) / 4)
    points = []
    for t in range(0, 1440, step):
        h = angle(t)
        alt = math.degrees(math.asin(math.cos(math.radians(51)) * math.cos(h)))
        if alt <= 0:
            continue
        az = math.degrees(math.atan2(-math.sin(h), -math.sin(math.radians(51)) * math.cos(h))) % 360
        points.append(((az - 80) * 5, (90 - alt) * 5))
    gaps = [math.dist(a, b) for a, b in zip(points, points[1:])]
    return {'step_min': step, 'visible_samples': len(points), 'largest_gap_px': round(max(gaps), 3)}

print(json.dumps([run(i) for i in (60, 10, 1)], indent=2))
