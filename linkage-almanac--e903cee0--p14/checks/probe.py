"""V0. Compare a fixed circle root with continuation through a collinear change point."""
import json
import math


def root(degrees, sign):
    theta = math.radians(degrees)
    a = complex(math.cos(theta), math.sin(theta))
    vec = 4 - a
    distance = abs(vec)
    axis = vec / distance
    along = (4**2 - 1 + distance**2) / (2 * distance)
    height = math.sqrt(max(0, 4**2 - along**2))
    return a + (along + sign * 1j * height) * axis


if __name__ == "__main__":
    rows = []
    for angle in (12, 75, 156, 180, 204, 285, 348):
        a = math.radians(angle)
        oracle = 4 + complex(math.cos(a), math.sin(a))
        rows.append(dict(deg=angle, fixed_error=abs(root(angle, 1) - oracle),
                         continued_error=abs(root(angle, 1 if angle <= 180 else -1) - oracle)))
    assert max(r["continued_error"] for r in rows) < 1e-12
    assert max(r["fixed_error"] for r in rows) > 1
    print(json.dumps(rows, indent=2))
