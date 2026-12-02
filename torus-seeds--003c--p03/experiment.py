"""Reproduce the paired sampling experiment and a selected point-set figure."""
import argparse
import csv
from pathlib import Path

import numpy as np

from measures import audit
from torus import sample


def paired_run(seed, radius, k, caps):
    traces = {m: sample(m, seed, radius, max(caps), k) for m in ("bridson", "global")}
    rows, layouts = [], {}
    for cap in caps:
        cost = min(cap, traces["bridson"].attempts)
        for method, trace in traces.items():
            points = trace.at(cost)
            metrics = audit(points)
            if metrics["min_pair"] is not None and metrics["min_pair"] < radius - 1e-12:
                raise ValueError(f"Spacing violation in {method}, seed {seed}, cap {cap}")
            at_cap = trace.at(min(cap, trace.attempts))
            rows.append({
                "seed": seed, "cap": cap, "method": method, "attempted": cost,
                "count": len(points), "at_cap_count": len(at_cap), **metrics,
            })
            layouts[cap, method] = points
    return rows, layouts


def summarize(rows):
    summaries = []
    rng = np.random.default_rng(9270)
    seeds = sorted({row["seed"] for row in rows})
    draws = rng.integers(len(seeds), size=(10000, len(seeds)))
    by_key = {(r["cap"], r["method"], r["seed"]): r for r in rows}
    for cap in sorted({row["cap"] for row in rows}):
        for metric in ("count", "hole", "low_power", "sector_cv"):
            local, uniform = (
                np.array([by_key[cap, method, s][metric] for s in seeds])
                for method in ("bridson", "global")
            )
            diff = local - uniform
            lo, hi = np.quantile(diff[draws].mean(axis=1), [0.025, 0.975])
            summaries.append({
                "cap": cap, "metric": metric, "pairs": len(seeds),
                "bridson": local.mean(), "global": uniform.mean(),
                "delta": diff.mean(), "lower": lo, "upper": hi,
            })
    return summaries


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v, ".12g") if isinstance(v, (float, np.floating)) else v
                             for k, v in row.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--radius", type=float, default=0.075, help="Minimum centre spacing, up to 0.25")
    parser.add_argument("--caps", type=int, nargs="+", default=[128, 1024, 8192])
    parser.add_argument("--k", type=int, default=16, help="Proposals allowed per active-point visit")
    parser.add_argument("--start-seed", type=int, default=4100)
    parser.add_argument("--seeds", type=int, default=32, help="Number of sequential paired seeds")
    args = parser.parse_args()
    if not (0 < args.radius <= 0.25 and args.k >= 1 and args.seeds >= 2 and min(args.caps) >= 1):
        parser.error("require 0 < radius <= 0.25, positive k and caps, and at least two paired seeds")
    caps = sorted(set(args.caps))
    rows, example = [], {}
    for seed in range(args.start_seed, args.start_seed + args.seeds):
        per_seed, layouts = paired_run(seed, args.radius, args.k, caps)
        rows.extend(per_seed)
        if seed == args.start_seed:
            example = layouts
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "trials.csv", rows)
    summary = summarize(rows)
    write_csv(args.output / "summary.csv", summary)
    write_csv(args.output / "settings.csv", [{
        "radius": args.radius, "k": args.k, "caps": ",".join(map(str, caps)),
        "start_seed": args.start_seed, "seeds": args.seeds, "bootstrap_seed": 9270,
    }])
    coords = [
        {"seed": args.start_seed, "cap": cap, "method": method, "index": i, "x": x, "y": y}
        for (cap, method), points in example.items() for i, (x, y) in enumerate(points)
    ]
    write_csv(args.output / "points.csv", coords)
    from figure import render
    render(example, summary, args.start_seed, args.radius, args.output / "comparison.png")
    print(f"{len(rows)} trial rows, {len(summary)} summary rows → {args.output}")


if __name__ == "__main__":
    main()
