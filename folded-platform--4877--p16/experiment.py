"""V0. Section through the paper, measured in mm. A zero-thickness sheet."""
import json
from math import cos, pi, sin


def section(a, m, b, angle):
    """Keep left and right wings parallel; rotate the center layer under A."""
    if not 0 < a < m < b < 297 or not 0 <= angle <= 180:
        raise ValueError("expected 0 < A < M < B < 297 and angle from 0 to 180")
    angle *= pi / 180
    h = m - a
    valley = (a + h * cos(angle), -h * sin(angle))
    target = (valley[0] + b - m, valley[1])
    return [[round(j, 6) for j in p] for p in [(a, 0), valley, target]]


if __name__ == "__main__":
    observations = []
    for m in (148.5, 149.5):
        for angle in (0, 90, 180):
            pts = section(90, m, 207, angle)
            observations.append(dict(m=m, angle=angle, a_valley_target=pts))
    assert observations[2]["a_valley_target"][2] == [90, 0]
    assert observations[5]["a_valley_target"][2] == [88, 0]
    print(json.dumps(observations, indent=2))
