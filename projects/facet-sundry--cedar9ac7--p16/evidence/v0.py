"""Small analytical cut test. Positive distance points toward the interior."""
import math


def nearest(point, vertices):
    edges = []
    for a, b in zip(vertices, vertices[1:] + vertices[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length, dx / length
        edges.append(((point[0] - a[0]) * nx + (point[1] - a[1]) * ny, nx, ny))
    return min(edges)


def profile(distance):
    # A 4-unit lip climbs 3 units; the next 8 units climb 2.
    return min(max(distance, 0), 4) * .75 + min(max(distance - 4, 0), 8) * .25


rect = [(0, 0), (80, 0), (80, 60), (0, 60)]
for p in [(40, 2), (2, 30), (78, 30), (40, 58), (40, 30), (-3, 30)]:
    d, nx, ny = nearest(p, rect)
    print(f"{p}: d={d:g}, inward=({nx:g},{ny:g}), height={profile(d):g}")
assert [profile(x) for x in (0, 2, 4, 8, 12, 24)] == [0, 1.5, 3, 4, 5, 5]
assert nearest((40, 2), rect)[0] == nearest((2, 30), rect)[0] == 2
assert nearest((40, 2), rect)[1:] != nearest((2, 30), rect)[1:]
assert nearest((-3, 30), rect)[0] < 0
