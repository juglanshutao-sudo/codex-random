"""Simple contour checks, using exact float coordinates for uncertain turns."""
from fractions import Fraction


def turn(a, b, c):
    left = (b[0] - a[0]) * (c[1] - a[1])
    right = (b[1] - a[1]) * (c[0] - a[0])
    cross = left - right
    if abs(cross) <= max(1e-300, 1e-15 * (abs(left) + abs(right))):
        # Resolve collinearity and products close to cancellation exactly.
        ax, ay = map(Fraction, a)
        bx, by = map(Fraction, b)
        cx, cy = map(Fraction, c)
        cross = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    return (cross > 0) - (cross < 0)


def within(a, b, p):
    return all(min(x, y) <= z <= max(x, y) for x, y, z in zip(a, b, p))


def intersects(a, b, c, d):
    ab_c, ab_d = turn(a, b, c), turn(a, b, d)
    cd_a, cd_b = turn(c, d, a), turn(c, d, b)
    return ((ab_c * ab_d < 0 and cd_a * cd_b < 0)
            or (ab_c == 0 and within(a, b, c))
            or (ab_d == 0 and within(a, b, d))
            or (cd_a == 0 and within(c, d, a))
            or (cd_b == 0 and within(c, d, b)))


def contour_error(points):
    if len(points) < 3:
        return "expected three distinct vertices"
    seen = set()
    for i, point in enumerate(points):
        if point in seen:
            return f"vertex {i + 1} repeats an earlier vertex"
        seen.add(point)

    for i, (a, b, c) in enumerate(zip(points[-1:] + points[:-1], points, points[1:] + points[:1])):
        if turn(a, b, c) == 0 and (within(a, b, c) or within(b, c, a)):
            return f"adjacent edges overlap at vertex {i + 1}"

    edges = list(zip(points, points[1:] + points[:1]))
    boxes = [(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]))
             for a, b in edges]
    for i, (a, b) in enumerate(edges):
        lx, rx, ty, by = boxes[i]
        # Neighbors already passed the shared-vertex check above.
        for j in range(i + 2, len(edges) - (i == 0)):
            other_lx, other_rx, other_ty, other_by = boxes[j]
            if rx < other_lx or other_rx < lx or by < other_ty or other_by < ty:
                continue
            if intersects(a, b, *edges[j]):
                return f"edges {i + 1} and {j + 1} cross or touch"
    return None
