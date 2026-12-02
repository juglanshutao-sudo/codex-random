"""Reproduce the registered two-layout, three-size paired experiment."""
import argparse
import hashlib
from itertools import permutations
import json
from pathlib import Path
import platform
import random
from statistics import mean, median
import sys
from time import process_time_ns

from aisle import Closure, SOLVERS, Warehouse, route_record

HERE = Path(__file__).resolve().parent
RACKS = (2, 5, 8, 11, 14)
LAYOUTS = ("ends", "middle")
SIZES = (4, 8, 12)


def case(layout, seed, n):
    cross = (0, 14) if layout == "ends" else (0, 7, 14)
    grid = ["".join("#" if x in RACKS and y not in cross else "." for x in range(17))
            for y in range(15)]
    pool = [[x, y] for y in range(1, 14) if y != 7
            for x in range(17) if x - 1 in RACKS or x + 1 in RACKS]
    random.Random(seed).shuffle(pool)
    return {"grid": grid, "depot": [0, 0], "picks": pool[:n]}


def brute(dist):
    return min(sum(dist[a][b] for a, b in zip((0, *p), (*p, 0)))
               for p in permutations(range(1, len(dist))))


def evaluate(layout, seed, n):
    obj = case(layout, seed, n)
    warehouse = Warehouse.parse(obj)
    start = process_time_ns()
    closure = Closure(warehouse)
    build_ns = process_time_ns() - start
    routes = {}
    for method, solve in SOLVERS.items():
        times = []
        for _ in range(3):
            start = process_time_ns()
            order, counts = solve(closure.dist)
            times.append(process_time_ns() - start)
        record = route_record(closure, method, order, counts)
        record.update(cpu_ns=times, median_cpu_ns=median(times))
        routes[method] = record
    optimal = routes["exact"]["steps"]
    enumerated = brute(closure.dist) if n == 4 else None
    if enumerated is not None and optimal != enumerated:
        raise AssertionError("enumeration disagrees with exact")
    if not optimal <= routes["two-opt"]["steps"] <= routes["nearest"]["steps"]:
        raise AssertionError("route cost ordering")
    for r in routes.values():
        r["gap_pct"] = 100 * (r["steps"] - optimal) / optimal
    return dict(layout=layout, seed=seed, n=n, picks=obj["picks"], build_cpu_ns=build_ns,
                brute_steps=enumerated, routes=routes)


def summarize(rows):
    groups = []
    for layout in LAYOUTS:
        for n in SIZES:
            batch = [r for r in rows if r["layout"] == layout and r["n"] == n]
            for method in SOLVERS:
                routes = [r["routes"][method] for r in batch]
                gaps = [r["gap_pct"] for r in routes]
                groups.append(dict(layout=layout, n=n, method=method, cases=len(batch),
                                   mean_gap_pct=mean(gaps), max_gap_pct=max(gaps),
                                   optimal_hits=gaps.count(0), median_solver_us=median(
                                       r["median_cpu_ns"] for r in routes) / 1000,
                                   median_build_us=median(r["build_cpu_ns"] for r in batch) / 1000))
    large = [r for r in rows if r["n"] == 12]
    improvement = mean(r["routes"]["nearest"]["gap_pct"] - r["routes"]["two-opt"]["gap_pct"]
                       for r in large)
    # Ratio of the method-specific medians over the forty lines.
    ratio = median(r["routes"]["exact"]["median_cpu_ns"] for r in large) / median(
        r["routes"]["two-opt"]["median_cpu_ns"] for r in large)
    missed = sum(r["routes"]["two-opt"]["gap_pct"] > 0 for r in large if r["layout"] == "ends")
    worst = max(rows, key=lambda r: r["routes"]["two-opt"]["gap_pct"])
    return dict(groups=groups, hypotheses={
        "H1": {"mean_paired_improvement_pp": improvement, "supported": improvement >= 3},
        "H2": {"median_cpu_ratio": ratio, "supported": ratio >= 10},
        "H3": {"ends_12_suboptimal_count": missed, "supported": missed >= 1}},
        worst_two_opt={k: worst[k] for k in ("layout", "n", "seed")})


def save_json(directory, name, obj):
    (directory / name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new or empty output directory")
    args = parser.parse_args()
    output = args.output
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error("output must be a new or empty directory")
    output.mkdir(parents=True, exist_ok=True)
    rows = [evaluate(layout, seed, n) for layout in LAYOUTS for n in SIZES for seed in range(201, 221)]
    with (output / "raw.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")
    summary = summarize(rows)
    save_json(output, "summary.json", summary)
    save_json(output, "worst-order.json", case(**summary["worst_two_opt"]))
    files = ["registration.md", "aisle.py", "experiment.py"]
    save_json(output, "environment.json", {
        "python": sys.version, "platform": platform.platform(), "timer": "time.process_time_ns",
        "solver_repetitions": 3, "sources_sha256": {
            f: hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in files}})
    print(json.dumps(dict(cases=len(rows), hypotheses=summary["hypotheses"],
                          worst=summary["worst_two_opt"]), indent=2))


if __name__ == "__main__":
    main()
