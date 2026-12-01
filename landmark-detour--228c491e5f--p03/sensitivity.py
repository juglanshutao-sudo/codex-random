"""Post-registration endpoint-sampling sensitivity analysis on the frozen grids."""
import json
import random
from statistics import mean, median

from grid import Landmarks, bfs, search, validate
from study import SIZES, make_grid, pairs, save_table


def additional_pairs(grid, walls, seed):
    rng = random.Random(seed + 10000)
    left_wall = (grid.width-1)//(walls+1)
    right_wall = walls*(grid.width-1)//(walls+1)
    same_side = []
    for pool in ([v for v in grid.out if grid.xy(v)[0] < left_wall],
                 [v for v in grid.out if grid.xy(v)[0] > right_wall]):
        endpoints = rng.sample(pool, 50)
        same_side.extend(zip(endpoints[:25], endpoints[25:]))
    mixed = random.Random(seed+20000).sample(list(grid.out), 100)
    return {"registered_crossing": pairs(grid, walls, seed),
            "same_outer_chamber": same_side, "uniform": list(zip(mixed[:50], mixed[50:]))}


def run(directory):
    directory.mkdir(exist_ok=True, parents=True)
    raw, groups = [], []
    for w, h, walls, seed in SIZES:
        grid = make_grid(w, h, walls, "barrier")
        index = Landmarks(grid, 4)
        for sample, queries in additional_pairs(grid, walls, seed).items():
            batch = []
            for idx, (s,t) in enumerate(queries, start=1):
                truth = bfs(grid.out,s)[0][t]
                row = dict(map=f"barrier-{w}x{h}", sample=sample, pair=idx,
                           sx=grid.xy(s)[0], sy=grid.xy(s)[1], tx=grid.xy(t)[0], ty=grid.xy(t)[1],
                           distance=truth)
                for name, estimate in [("manhattan", grid.manhattan), ("alt4", index.bound)]:
                    result = search(grid, s, t, estimate)
                    if not validate(grid, result, s, t, truth):
                        raise ValueError(f"route mismatch for {name} at {row}")
                    row[f"{name}_bound"] = estimate(s,t)
                    for metric in ("expanded", "edge_scans", "heap_pushes", "heap_pops", "stale_pops"):
                        row[f"{name}_{metric}"] = getattr(result, metric)
                row["saved_scans"] = row["manhattan_edge_scans"] - row["alt4_edge_scans"]
                batch.append(row)
            raw.extend(batch)
            savings = [r["saved_scans"] for r in batch]
            groups.append(dict(map=batch[0]["map"], sample=sample, pairs=len(batch),
                               exact_manhattan=sum(r["manhattan_bound"]==r["distance"] for r in batch),
                               exact_alt4=sum(r["alt4_bound"]==r["distance"] for r in batch),
                               median_manhattan=median(r["manhattan_expanded"] for r in batch),
                               median_alt4=median(r["alt4_expanded"] for r in batch),
                               min_saved=min(savings), mean_saved=mean(savings), max_saved=max(savings),
                               alt4_fewer_scans=sum(x>0 for x in savings),
                               equal_scans=sum(x==0 for x in savings), alt4_more_scans=sum(x<0 for x in savings),
                               pre_scans=index.scans))
    save_table(directory/"queries.csv", raw)
    save_table(directory/"groups.csv", groups)
    sample_grid = make_grid(25, 17, 3, "sealed")
    s,t = pairs(sample_grid, 3, 1201)[0]
    s_component = bfs(sample_grid.out,s)[0]
    t_component = bfs(sample_grid.out,t)[0]
    # Label a component by its smallest row-major vertex.
    disconnected = dict(map="sealed-25x17", s=sample_grid.xy(s), t=sample_grid.xy(t),
                        s_component=min(s_component), t_component=min(t_component),
                        s_reachable=len(s_component), t_reachable=len(t_component),
                        all_vertices=len(sample_grid.out))
    (directory/"sealed-example.json").write_text(json.dumps(disconnected,indent=2)+"\n")
    return dict(paired_queries=len(raw), groups=len(groups), sealed_example=disconnected)
