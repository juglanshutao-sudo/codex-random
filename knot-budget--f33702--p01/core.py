"""Exact algorithms on a nonempty strictly increasing sequence of Fraction pairs."""
from fractions import Fraction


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


def frontier(points, max_knots):
    """Best observed knots for each at-most budget through max_knots, inclusive."""
    n = len(points)
    if n == 1:
        return [(0,)]
    costs = [[None] * n for _ in points]
    for right in range(1, n):
        for left in range(right):
            costs[left][right] = segment_witness(points, left, right)[0]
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
