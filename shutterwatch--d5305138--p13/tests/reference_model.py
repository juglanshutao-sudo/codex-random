"""Independent tiny specification models. No production imports are allowed here.

The case model is a hand-authored corridor timeline, not a second implementation
of the general post planner. The sound oracle uses repeated edge relaxation,
not the production Dijkstra routine.
"""


def corridor_assignment(tick, evidence_tick=1, delivered=3, expires=19):
    if tick < delivered or tick >= expires:
        return None
    return {'role': 'perimeter', 'post': [8, 1] if tick-evidence_tick < 8 else [10, 1],
            'evidence_tick': evidence_tick, 'expires': expires}


def sound_remaining(grid, closed_doors, source, volume):
    costs = {'.': 2, ',': 4, '=': 1, ':': 2, 'v': 4}
    cells = {(x, y) for y, row in enumerate(grid) for x, char in enumerate(row) if char != '#'}
    distances = {p: float('inf') for p in cells}
    distances[source] = 0
    for _ in range(len(cells)-1):
        changed = False
        for x, y in sorted(cells):
            for dx, dy in ((-1, 0), (0, -1), (1, 0), (0, 1)):
                q = (x+dx, y+dy)
                if q not in cells:
                    continue
                candidate = distances[(x, y)] + costs[grid[q[1]][q[0]]] + (7 if q in closed_doors else 0)
                if candidate < distances[q]:
                    distances[q] = candidate
                    changed = True
        if not changed:
            break
    return {p: volume-cost for p, cost in distances.items() if cost < volume}
