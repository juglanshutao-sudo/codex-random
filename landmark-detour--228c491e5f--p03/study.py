"""Deterministic registered workload and full query-level results."""
import csv
import json
import math
import random
from pathlib import Path
from statistics import mean, median

from grid import Grid, Landmarks, bfs, search, validate, zero

SIZES = [(25, 17, 3, 1201), (33, 23, 4, 1202), (41, 29, 5, 1203)]


def make_grid(w, h, count, layout):
    cells = [list("."*w) for _ in range(h)]
    if layout != "open":
        for i in range(1, count+1):
            x = i*(w-1)//(count+1)
            gap = {1, 2} if i % 2 else {h-3, h-2}
            if layout == "sealed" and i == (count+1)//2:
                gap = set()
            for y in range(h):
                if y not in gap:
                    cells[y][x] = "#"
    return Grid(["".join(row) for row in cells])


def pairs(grid, count, seed):
    left = (grid.width-1)//(count+1)
    right = count*(grid.width-1)//(count+1)
    rng = random.Random(seed)
    west = rng.sample([v for v in grid.out if grid.xy(v)[0] < left], 50)
    east = rng.sample([v for v in grid.out if grid.xy(v)[0] > right], 50)
    return list(zip(west[:25], east[:25])) + list(zip(east[25:], west[25:]))


def save_table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(directory):
    directory.mkdir(exist_ok=True, parents=True)
    maps = directory/"maps"
    maps.mkdir(exist_ok=True)
    raw, groups = [], []
    for w, h, count, seed in SIZES:
        for layout in ("barrier", "open", "sealed"):
            grid = make_grid(w, h, count, layout)
            name = f"{layout}-{w}x{h}"
            (maps/f"{name}.txt").write_text("\n".join(grid.rows)+"\n")
            methods = [("dijkstra", zero, 0, 0), ("manhattan", grid.manhattan, 0, 0)]
            for budget in (1, 2, 4):
                index = Landmarks(grid, budget)
                methods.append((f"alt{budget}", index.bound, index.scans, index.entries))
            batch = {method: [] for method, *_ in methods}
            for idx, (s, t) in enumerate(pairs(grid, count, seed)):
                truth = bfs(grid.out, s)[0].get(t)
                for method, heuristic, pre_scan, entries in methods:
                    result = search(grid, s, t, heuristic)
                    row = dict(map=name, pair=idx+1, sx=grid.xy(s)[0], sy=grid.xy(s)[1],
                               tx=grid.xy(t)[0], ty=grid.xy(t)[1], method=method,
                               oracle=truth, distance=result.distance, start_bound=heuristic(s, t),
                               expanded=result.expanded, edge_scans=result.edge_scans,
                               valid=int(validate(grid, result, s, t, truth)))
                    raw.append(row)
                    batch[method].append(row)
            baseline = batch["manhattan"]
            for method, _, pre_scan, entries in methods:
                rows = batch[method]
                med = median(r["expanded"] for r in rows)
                saved = mean(a["edge_scans"]-b["edge_scans"] for a,b in zip(baseline,rows))
                groups.append(dict(map=name, method=method, queries=len(rows),
                                   median_expanded=med, reduction=1-med/median(r["expanded"] for r in baseline),
                                   mean_scans=mean(r["edge_scans"] for r in rows), pre_scans=pre_scan,
                                   distance_entries=entries, mean_saved_scans=saved,
                                   break_even_queries=math.ceil(pre_scan/saved) if saved > 0 else None,
                                   invalid=sum(1-r["valid"] for r in rows)))
    correct = all(r["valid"] for r in raw)
    impacts = {r["map"]:r["reduction"] for r in groups
               if r["method"] == "alt4" and r["map"].startswith("barrier-")}
    verdict = dict(correct=correct, efficiency_supported=correct and min(impacts.values())>=0.2,
                   barrier_alt4_reductions=impacts, total_method_queries=len(raw),
                   distance_or_path_failures=sum(1-r["valid"] for r in raw))
    save_table(directory/"queries.csv", raw)
    save_table(directory/"groups.csv", groups)
    (directory/"verdict.json").write_text(json.dumps(verdict, indent=2)+"\n")
    return verdict
