"""Independent exhaustive position + gate-state search. No game implementation is imported."""
from collections import deque
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTIONS = {'U': (-1, 0), 'L': (0, -1), 'D': (1, 0), 'R': (0, 1)}

def load_chambers():
    source = (ROOT / 'chambers.js').read_text()
    return json.loads(source.split('=', 1)[1].strip().rstrip(';'))

def solve(rows, gates=True):
    start, end = [(y, row.index(s)) for s in 'SE' for y, row in enumerate(rows) if s in row]
    frontier = deque([(start, frozenset(), '')])
    visited = {(start, frozenset())}
    solutions = []
    while frontier:
        pos, open_groups, path = frontier.popleft()
        if pos == end:
            solutions.append(path)
            continue
        for key, (dy, dx) in DIRECTIONS.items():
            y, x = pos[0]+dy, pos[1]+dx
            if not (0 <= y < len(rows) and 0 <= x < len(rows[y])):
                continue
            tile = rows[y][x]
            if tile == '#':
                continue
            if gates and tile in 'ABC' and tile.lower() not in open_groups:
                continue
            if gates and tile in '123' and 'abc'[int(tile)-1] in open_groups:
                continue
            after = open_groups ^ {tile} if gates and tile in 'abc' else open_groups
            state = ((y, x), after)
            if state not in visited:
                visited.add(state)
                frontier.append((state[0], state[1], path+key))
    return (solutions[0] if solutions else None), len(visited)

def stats(rows):
    route, count = solve(rows)
    if route is None:
        return None
    distance = len(solve(rows, False)[0]); y, x = next((y,row.index('S')) for y,row in enumerate(rows) if 'S' in row)
    hits = ''
    for key in route:
        dy, dx = DIRECTIONS[key]; y += dy; x += dx
        if rows[y][x] in 'abc':
            hits += rows[y][x]
    return dict(shortest=len(route), unlatched_distance=distance, reachable_states=count, plate_visits=hits, route=route)

if __name__ == '__main__':
    print(json.dumps([{ 'chamber': item['name'], **stats(item['rows'])} for item in load_chambers()],indent=2))
