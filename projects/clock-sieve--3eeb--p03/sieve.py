"""Skew estimators operating only on matched integer nanosecond timestamps."""
from itertools import combinations, pairwise
from statistics import median

PPM = 1_000_000


def coordinates(pairs):
    pairs = sorted(pairs)
    if len(pairs) < 2:
        raise ValueError("need at least two timestamp pairs")
    s0, r0 = pairs[0]
    points = [(s - s0, (r - r0) - (s - s0)) for s, r in pairs]
    if any(a[0] == b[0] for a, b in pairwise(points)):
        raise ValueError("duplicate send_ns; each sender timestamp must be unique")
    return points


def ols(points):
    # Integer products retain differences even with large timestamp epochs.
    n = len(points)
    sx = sum(x for x, y in points)
    sy = sum(y for x, y in points)
    sxy = sum(x*y for x, y in points)
    sxx = sum(x*x for x, y in points)
    return (n*sxy - sx*sy) / (n*sxx - sx*sx)


def slope(a, b):
    return (b[1] - a[1]) / (b[0] - a[0])


def lower_hull(points):
    hull = []
    for p in points:
        while len(hull) >= 2:
            a, b = hull[-2:]
            if (b[1]-a[1])*(p[0]-b[0]) < (p[1]-b[1])*(b[0]-a[0]):
                break
            hull.pop()
        hull.append(p)
    n = len(points)
    sx = sum(p[0] for p in points)
    slopes = [slope(a, b) for a, b in pairwise(hull) if n*a[0] <= sx <= n*b[0]]
    return sum(slopes) / len(slopes)


def anchored(points, pilot, windows, q):
    n = len(points)
    if not 2 <= windows <= min(256, n):
        raise ValueError("windows must be between 2 and min(256, number of pairs)")
    if not 0 <= q <= 1:
        raise ValueError("q must be in [0, 1]")
    anchors = []
    for i in range(windows):
        window = points[i*n//windows : (i+1)*n//windows]
        ranked = sorted(window, key=lambda p: p[1] - pilot*p[0])
        anchors.append(ranked[int((len(window)-1)*q)])
    return median(slope(a, b) for a, b in combinations(anchors, 2))


def estimate(pairs, windows=12, q=0.10):
    points = coordinates(pairs)
    pilot = ols(points)
    return {"ols_ppm": pilot * PPM, "anchor_ppm": anchored(points, pilot, windows, q) * PPM,
            "lp_ppm": lower_hull(points) * PPM}
