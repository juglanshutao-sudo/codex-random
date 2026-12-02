"""A direct optical difference check using the Python standard library only."""
import json
from math import cos, radians, sin

truth = [10.0, 3.0, -4.0]
angles = [0, 45, 90, 135]
readings = [
    (truth[0] + truth[1] * cos(radians(2*a)) + truth[2] * sin(radians(2*a))) / 2
    for a in angles
]
stokes = [sum(readings)/2, readings[0]-readings[2], readings[1]-readings[3]]
assert max(abs(a-b) for a, b in zip(stokes, truth)) < 1e-12
print(json.dumps(dict(angles_deg=angles, truth=truth, intensities=readings, recovered=stokes), indent=2))
