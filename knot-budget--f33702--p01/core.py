"""Exact algorithms on a nonempty strictly increasing sequence of Fraction pairs."""
from fractions import Fraction
from math import lcm


def segment_witness(points, left, right):
    """(absolute residual, earliest worst index, interpolated value)."""
    start, value = points[left]
    peak = Fraction(0), left, value
    if left == right:
        return peak
    end, final = points[right]
    slope = (final - value) / (end - start)
    for k in range(left + 1, right):
        x, y = points[k]
        fitted = value + slope * (x - start)
        error = abs(y - fitted)
        if error > peak[0]:
            peak = error, k, fitted
    return peak


def _extend(start, sample, epsilon, lower, upper):
    delta_t = sample[0] - start[0]
    delta_y = sample[1] - start[1]
    slope = delta_y / delta_t
    feasible = lower is None or lower <= slope <= upper
    lo = (delta_y - epsilon) / delta_t
    hi = (delta_y + epsilon) / delta_t
    if lower is None:
        return feasible, lo, hi
    return feasible, max(lower, lo), min(upper, hi)


def greedy(points, epsilon):
    """First infeasible observed endpoint commits its predecessor."""
    knots = [0]
    lower = upper = None
    for end in range(1, len(points)):
        ok, lower, upper = _extend(points[knots[-1]], points[end], epsilon, lower, upper)
        if not ok:
            knots.append(end - 1)
            _, lower, upper = _extend(points[end - 1], points[end], epsilon, None, None)
    if len(points) > 1:
        knots.append(len(points) - 1)
    return tuple(knots)


def optimal(points, epsilon):
    """Shortest path through feasible observed-endpoint shortcuts."""
    n = len(points)
    distance = [0] + [n] * (n - 1)
    parent = [None] * n
    for left in range(n - 1):
        lower = upper = None
        for right in range(left + 1, n):
            ok, lower, upper = _extend(points[left], points[right], epsilon, lower, upper)
            if ok and distance[left] + 1 < distance[right]:
                distance[right] = distance[left] + 1
                parent[right] = left
            # A failed endpoint alone says nothing about a future endpoint.
            if lower > upper:
                break
    path = [n - 1]
    while path[-1] != 0:
        path.append(parent[path[-1]])
    return tuple(reversed(path))


def _scaled_axis(values):
    """Use integer coordinates when their common denominator remains modest."""
    scale = 1
    for value in values:
        scale = lcm(scale, value.denominator)
        if scale.bit_length() > 256:
            return values, 1
    return [v.numerator * (scale // v.denominator) for v in values], scale


def _append_hull(hull, point, direction):
    while len(hull) >= 2:
        ax, ay = hull[-2]
        bx, by = hull[-1]
        cross = (bx-ax)*(point[1]-ay) - (by-ay)*(point[0]-ax)
        if direction * cross < 0:
            break
        hull.pop()
    hull.append(point)


def _support_error(hull, origin, dx, dy, direction):
    # Signed displacement from the candidate chord is unimodal along a
    # matching convex chain. Use cross products until the final conversion.
    lo, hi = 0, len(hull) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        ax, ay = hull[mid]
        bx, by = hull[mid + 1]
        rise = (by-ay)*dx - (bx-ax)*dy
        if direction * rise > 0:
            lo = mid + 1
        else:
            hi = mid
    x, y = hull[lo]
    return direction * ((y-origin[1])*dx - (x-origin[0])*dy)


def shortcut_costs(points):
    """All exact vertical chord errors using growing upper and lower hulls."""
    xs, _ = _scaled_axis([x for x, y in points])
    ys, y_scale = _scaled_axis([y for x, y in points])
    scaled = list(zip(xs, ys))
    size = len(points)
    costs = [[None] * size for _ in points]
    for left, origin in enumerate(scaled):
        upper, lower = [origin], [origin]
        for right in range(left + 1, size):
            end = scaled[right]
            dx, dy = end[0] - origin[0], end[1] - origin[1]
            above = _support_error(upper, origin, dx, dy, 1)
            below = _support_error(lower, origin, dx, dy, -1)
            costs[left][right] = Fraction(max(above, below), dx * y_scale)
            _append_hull(upper, end, 1)
            _append_hull(lower, end, -1)
    return costs


def frontier(points, max_knots):
    """Best observed knots for each at-most budget through max_knots, inclusive."""
    n = len(points)
    if n == 1:
        return [(0,)]
    costs = shortcut_costs(points)
    previous = [Fraction(0)] + [None] * (n - 1)
    parents = []
    best_cost = None
    entries = []
    for segments in range(1, max_knots):
        current = [None] * n
        parent = [None] * n
        for right in range(segments, n):
            for left in range(segments - 1, right):
                if previous[left] is None:
                    continue
                error = max(previous[left], costs[left][right])
                if current[right] is None or error < current[right]:
                    current[right], parent[right] = error, left
        parents.append(parent)
        if best_cost is None or current[-1] < best_cost:
            best_cost = current[-1]
            path = [n - 1]
            for layer in reversed(parents):
                path.append(layer[path[-1]])
            best_path = tuple(reversed(path))
        entries.append(best_path)
        previous = current
    return entries
