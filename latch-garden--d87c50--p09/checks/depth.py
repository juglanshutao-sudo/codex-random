"""Test necessity and unavoidable re-entry by removing legal transitions from the oracle."""
from collections import deque
import json
from solve import DIRECTIONS, load_chambers, solve


def minimum_plate_visits(rows, once=False):
    """0–1 BFS with cost one on entering a plate, zero on any other legal step."""
    start = next((y, row.index('S'), frozenset()) for y, row in enumerate(rows) if 'S' in row)
    frontier = deque([start]); distance = {start: 0}
    while frontier:
        current = frontier.popleft()
        y, x, active = current
        if rows[y][x] == 'E':
            return distance[current]
        for dy, dx in DIRECTIONS.values():
            yy, xx = y + dy, x + dx
            if not (0 <= yy < len(rows) and 0 <= xx < len(rows[yy])):
                continue
            tile = rows[yy][xx]
            if tile == '#' or (tile in 'ABC' and tile.lower() not in active):
                continue
            if tile in '123' and 'abc'[int(tile)-1] in active:
                continue
            hit = tile in 'abc'
            if once and hit and tile in active:
                continue
            state = (yy, xx, active ^ {tile} if hit else active)
            cost = distance[current] + int(hit)
            if cost < distance.get(state, float('inf')):
                distance[state] = cost
                if hit:
                    frontier.append(state)
                else:
                    frontier.appendleft(state)
    return None


if __name__ == '__main__':
    reports = []
    for i, chamber in enumerate(load_chambers()):
        rows = chamber['rows']
        families = [c for c in 'abc' if c in ''.join(rows)]
        necessary = [c for c in families if solve([r.replace(c,'.') for r in rows])[0] is None]
        once = minimum_plate_visits(rows, once=True)
        report = dict(chamber=chamber['name'], minimum_plate_entries=minimum_plate_visits(rows), necessary_families=necessary, possible_without_repeat=once is not None)
        assert chamber['shortestWalk'] == len(solve(rows)[0]), report
        assert chamber['fewestFlips'] == report['minimum_plate_entries'], report
        assert necessary == families, report
        assert (once is None) == (i >= 3), report
        reports.append(report)
    print(json.dumps(reports, indent=2))
