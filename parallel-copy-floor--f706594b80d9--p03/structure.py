"""Count required final writes and extra saves from the input graph alone."""
from collections import Counter


def cycle_bound(goal):
    """Return (changed, pure_cycles) following each destination's required source."""
    reads = Counter(goal)
    finished = set()
    pure = []
    for root in range(len(goal)):
        trail = []
        index = {}
        vertex = root
        while vertex not in finished and vertex not in index:
            index[vertex] = len(trail)
            trail.append(vertex)
            vertex = goal[vertex]
        if vertex in index:
            cycle = trail[index[vertex]:]
            if len(cycle) > 1 and all(reads[v] == 1 for v in cycle):
                pure.append(cycle)
        finished.update(trail)
    return sum(dst != src for dst, src in enumerate(goal)), pure
