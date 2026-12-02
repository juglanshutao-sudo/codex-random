"""Replay single-grain disturbances on a finite open square lattice."""
import argparse
from collections import deque
from functools import lru_cache
import json
from pathlib import Path
import sys


@lru_cache(maxsize=16)
def neighbors(n):
    result = []
    for i in range(n * n):
        r, c = divmod(i, n)
        result.append(tuple(y*n+x for y, x in ((r-1,c), (r+1,c), (r,c-1), (r,c+1))
                            if 0 <= y < n and 0 <= x < n))
    return tuple(result)


def serial(start, site, graph):
    """A FIFO queue of legal single firings, including sink edge multiplicity."""
    grid = start.copy()
    grid[site] += 1
    odometer = [0] * len(grid)
    queue = deque([site] if grid[site] >= 4 else [])
    lost = 0
    while queue:
        i = queue.popleft()
        grid[i] -= 4
        odometer[i] += 1
        if grid[i] >= 4:
            queue.append(i)
        lost += 4 - len(graph[i])
        for j in graph[i]:
            grid[j] += 1
            if grid[j] == 4:
                queue.append(j)
    return grid, odometer, lost


def parallel(start, site, graph):
    """All sites unstable at the start of a round fire exactly once."""
    grid = start.copy()
    grid[site] += 1
    odometer = [0] * len(grid)
    profile = []
    lost = 0
    active = [site] if grid[site] >= 4 else []
    while active:
        profile.append(len(active))
        for i in active:
            grid[i] -= 4
            odometer[i] += 1
            lost += 4 - len(graph[i])
            for j in graph[i]:
                grid[j] += 1
        active = [i for i, h in enumerate(grid) if h >= 4]
    return grid, odometer, lost, profile


def measure(start, site, graph):
    final, counts, lost, profile = parallel(start, site, graph)
    if (final, counts, lost) != serial(start, site, graph):
        raise ArithmeticError("serial/parallel stabilization disagrees")
    if sum(start) + 1 != sum(final) + lost or sum(counts) != sum(profile):
        raise ArithmeticError("mass or activity accounting failed")
    for i, h in enumerate(final):
        expected = start[i] + int(i == site) - 4*counts[i] + sum(counts[j] for j in graph[i])
        if h != expected or not 0 <= h < 4:
            raise ArithmeticError("local conservation or stability failed")
    return dict(final=final, odometer=counts, lost=lost, profile=profile,
                size=sum(counts), duration=len(profile), area=sum(c > 0 for c in counts),
                peak=max(profile, default=0))


def recurrent(start, graph):
    """Dhar burning test with one parallel edge to the sink per missing neighbor."""
    unburnt = set(range(len(start)))
    while unburnt:
        burn = [i for i in unburnt if start[i] >= sum(j in unburnt for j in graph[i])]
        if not burn:
            return False
        unburnt.difference_update(burn)
    return True


def classify(edge, inside):
    sb, tb = edge["size"], edge["duration"]
    si, ti = inside["size"], inside["duration"]
    if not sb or not si:
        if sb == si:
            return "both_zero"
        return "edge_zero" if not sb else "interior_zero"
    if sb == si:
        return "both_tie" if tb == ti else "size_tie"
    if tb == ti:
        return "duration_tie"
    return "discordant" if (sb-si)*(tb-ti) < 0 else "concordant"


def parse_fixture(obj):
    if not isinstance(obj, dict):
        raise ValueError("expected an object with grid and sites")
    board, sites = obj.get("grid"), obj.get("sites")
    if not isinstance(board, list) or not 1 <= len(board) <= 64:
        raise ValueError("grid side must be 1..64")
    n = len(board)
    for row in board:
        if not isinstance(row, list) or len(row) != n:
            raise ValueError("grid must be square")
        if any(type(h) is not int or not 0 <= h <= 3 for h in row):
            raise ValueError("stable heights must be integers in 0..3")
    if not isinstance(sites, list) or not 1 <= len(sites) <= 256:
        raise ValueError("sites must contain 1..256 coordinates")
    for point in sites:
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError("each site must be [row,column]")
        if any(type(x) is not int or not 0 <= x < n for x in point):
            raise ValueError("sites must use zero-based integer coordinates inside the grid")
    return n, [h for row in board for h in row], sites


def rows(values, n):
    return [values[i:i+n] for i in range(0, len(values), n)]


def replay(obj):
    n, board, sites = parse_fixture(obj)
    graph = neighbors(n)
    result = []
    for r, c in sites:
        metrics = measure(board, r*n+c, graph)
        metrics["site"] = [r, c]
        for field in ("final", "odometer"):
            metrics[field] = rows(metrics[field], n)
        result.append(metrics)
    order = classify(*result) if len(result) == 2 else None
    order = {"edge_zero": "first_zero", "interior_zero": "second_zero"}.get(order, order)
    return dict(side=n, initial_mass=sum(board), recurrent=recurrent(board, graph),
                runs=result, pair_order=order)


def main():
    p = argparse.ArgumentParser(description="独立回放给定稳定盘上的每个单粒扰动，输出 JSON。")
    p.add_argument("input", help="JSON 路径，或 - 从标准输入读取")
    args = p.parse_args()
    try:
        source = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        print(json.dumps(replay(json.loads(source)), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        p.exit(2, f"输入错误 — {exc}\n")


if __name__ == "__main__":
    main()
