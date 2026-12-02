"""Bounded layout search for a fixed, hand-drawn footprint, with curator-selected placements."""
from random import Random
from solve import solve, stats

def candidates(footprint, objects, seed, budget, require_reentry=False):
    rng = Random(seed); floor = [(y,x) for y,row in enumerate(footprint) for x,tile in enumerate(row) if tile == '.']
    best = []
    for i in range(budget):
        rows = [list(row) for row in footprint]
        for (y,x), tile in zip(rng.sample(floor, len(objects)), objects): rows[y][x] = tile
        rows = [''.join(row) for row in rows]
        route, count = solve(rows)
        if route is None or (best and len(route) <= best[-1][0] and len(best) >= 4): continue
        s = stats(rows)
        if any(k in objects and k not in s['plate_visits'] for k in 'abc'): continue
        # A plate is mechanically necessary if disabling it makes the flower unreachable.
        if any(solve([r.replace(k,'.') for r in rows])[0] is not None for k in 'abc' if k in objects): continue
        if require_reentry and single_entry(rows): continue
        best.append((len(route), i, rows, s)); best.sort(reverse=True); best = best[:4]
    return best

def single_entry(rows):
    from collections import deque
    start = next((y,x) for y,r in enumerate(rows) for x,t in enumerate(r) if t=='S')
    queue=deque([(start, 0)]); seen=set(queue)
    while queue:
        (y,x),mask=queue.popleft()
        for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)):
            yy,xx=y+dy,x+dx
            if not (0<=yy<len(rows) and 0<=xx<len(rows[yy])): continue
            t=rows[yy][xx]; m=mask
            if t=='E': return True
            if t=='#' or (t in 'ABC' and not (1<<'ABC'.index(t))&mask) or (t in '123' and (1<<'123'.index(t))&mask):continue
            if t in 'abc':
                bit=1<<'abc'.index(t)
                if mask&bit: continue
                m|=bit
            nxt=((yy,xx),m)
            if nxt not in seen: seen.add(nxt);queue.append(nxt)
    return False

if __name__ == '__main__':
    tests = [
        (['###...###','##..#..##','#...#...#','#.##.##.#','#.......#','###...###'], 'SEaA1',14),
        (['##.....##','##.#.#.##','#...#...#','#.##.##.#','#.......#','##.###.##'], 'SEabAB',26),
        (['#...#...#','#.#...#.#','#...#...#','##.###.##','#.......#','#.##.##.#'], 'SEabA1B2',71),
        (['##.....##','#..#.#..#','#.#...#.#','#...#...#','##.###.##','#.......#'], 'SEabcABC12',96),
        (['#...#...#','#.#...#.#','#...#...#','##.#.#.##','#.......#','#.##.##.#'], 'SEabcABC123',119)
    ]
    for layout, objects, seed in tests:
        print(seed, candidates(layout, objects, seed, 22000, seed in (71,96,119))[:2], flush=True)
