#!/usr/bin/env python3
"""Estimate finite site-percolation crossing curves and their covariance."""
import argparse
import json
import math
from pathlib import Path
import platform
import random
import sys
from time import perf_counter

from lattice import adjacency, bfs_crossing, binomial_survival, exact_curves, threshold

PROBABILITIES = [.45, .50, .55, .60, .65, .70, .75]
DEFAULTS = dict(side=12, batches=64, budget=112, seed=23119)


def configuration(side, batches, budget, seed):
    if side < 1 or batches < 2 or budget < 7 or budget % 7:
        raise ValueError("side must be positive, batches >= 2, budget a positive multiple of 7")
    return dict(side=side, batches=batches, budget=budget, seed=seed)


def stream(seed, batch, arm):
    return random.Random(f"crossing-v1|{seed}|{batch}|{arm}")


def nz_batch(config, batch, neighbors):
    n = config["side"]**2
    rng = stream(config["seed"], batch, "permutation")
    counts = [0] * (n+1)
    for _ in range(config["budget"]):
        order = list(range(n))
        rng.shuffle(order)
        counts[threshold(order, config["side"], neighbors)] += 1
    return counts


def bfs_batch(config, batch):
    side, per_point = config["side"], config["budget"] // len(PROBABILITIES)
    wins, total_popped = [], 0
    for j, p in enumerate(PROBABILITIES):
        rng = stream(config["seed"], batch, f"bfs|{j}")
        win_count = 0
        for _ in range(per_point):
            occupied = [rng.random() < p for _ in range(side*side)]
            won, popped = bfs_crossing(occupied, side)
            win_count += int(won)
            total_popped += popped
        wins.append(win_count)
    return wins, total_popped


def simulate(config):
    neighbors = adjacency(config["side"])
    batches = []
    for batch in range(config["batches"]):
        counts = nz_batch(config, batch, neighbors)
        wins, popped = bfs_batch(config, batch)
        batches.append(dict(id=batch, threshold_histogram=counts, bfs_crossings=wins,
                            bfs_popped_sites=popped))
    return dict(schema=1, config=config, probabilities=PROBABILITIES, batches=batches)


def sample_statistics(rows):
    batches = len(rows)
    means, columns = [], []
    for values in zip(*rows):
        # Center small differences first; constant data then has exactly zero spread.
        anchor = values[0]
        offsets = [value - anchor for value in values]
        mean_offset = math.fsum(offsets) / batches
        means.append(anchor + mean_offset)
        columns.append([offset - mean_offset for offset in offsets])
    covariance = [[math.fsum(x*y for x, y in zip(left, right)) / (batches-1)
                   for right in columns] for left in columns]
    se = [math.sqrt(covariance[i][i] / batches) for i in range(len(means))]
    return dict(mean=means, batch_covariance=covariance, pooled_standard_error=se)


def ratio(a, b):
    return a/b if b > 0 else None


def validate(raw):
    if raw["schema"] != 1 or raw["probabilities"] != PROBABILITIES:
        raise ValueError("unsupported data version or probability grid")
    config = configuration(**raw["config"])
    if any(type(v) is not int for v in config.values()):
        raise ValueError("configuration fields must be integers")
    n, budget = config["side"]**2, config["budget"]
    if len(raw["batches"]) != config["batches"]:
        raise ValueError("batch count mismatch")
    # With fewer than side vacant sites at least one full vertical column is open.
    latest_crossing = n - config["side"] + 1
    for idx, row in enumerate(raw["batches"]):
        counts, wins = row["threshold_histogram"], row["bfs_crossings"]
        if (row["id"] != idx or len(counts) != n+1 or sum(counts) != budget or
                any(type(x) is not int or x < 0 for x in counts) or any(counts[:config["side"]])
                or any(counts[latest_crossing + 1:])):
            raise ValueError(f"invalid threshold histogram for batch {idx}")
        if (len(wins) != len(PROBABILITIES) or
                any(type(x) is not int or not 0 <= x <= budget//7 for x in wins)):
            raise ValueError(f"invalid BFS counts for batch {idx}")
        visits = row["bfs_popped_sites"]
        if type(visits) is not int or not 0 <= visits <= budget*n:
            raise ValueError(f"invalid BFS work counter for batch {idx}")
    return config


def analyze(raw):
    config = validate(raw)
    budget, n = config["budget"], config["side"]**2
    tables = [binomial_survival(n, p) for p in PROBABILITIES]
    nz_rows, bfs_rows = [], []
    activated = popped = 0
    for row in raw["batches"]:
        counts = row["threshold_histogram"]
        nz_rows.append([math.fsum(c*t for c, t in zip(counts, table))/budget for table in tables])
        bfs_rows.append([w/(budget//7) for w in row["bfs_crossings"]])
        activated += sum(k*c for k, c in enumerate(counts))
        popped += row["bfs_popped_sites"]
    stats = dict(permutation=sample_statistics(nz_rows), bfs=sample_statistics(bfs_rows))
    for arm in stats.values():
        matrix = arm["batch_covariance"]
        a, b = 2, 4
        diagonal = matrix[a][a] + matrix[b][b]
        full = max(0.0, diagonal-2*matrix[a][b])
        arm["central_contrast"] = dict(
            estimate=arm["mean"][b]-arm["mean"][a], variance_per_batch=full,
            diagonal_only_variance=diagonal, paired_over_diagonal=ratio(full, diagonal),
            pooled_standard_error=math.sqrt(full/config["batches"]))
        arm["adjacent_contrast_pooled_se"] = [
            math.sqrt(max(0.0, matrix[i][i] + matrix[i+1][i+1] - 2*matrix[i][i+1])/config["batches"])
            for i in range(6)]
    traces = [sum(arm["batch_covariance"][i][i] for i in range(7)) for arm in stats.values()]
    trace_ratio = ratio(*traces)
    contrast_ratio = stats["permutation"]["central_contrast"]["paired_over_diagonal"]
    grids = budget * config["batches"]

    def decision(value, limit):
        if value is None:
            return "undefined"
        return "met" if value <= limit else "missed"

    return dict(config=config, probabilities=PROBABILITIES, statistics=stats,
                batch_curves=dict(permutation=nz_rows, bfs=bfs_rows),
                work=dict(grids_per_arm=grids, permutation_insertions=activated,
                          bfs_site_draws=grids*n, bfs_popped_sites=popped),
                protocol=dict(registered_design=config == DEFAULTS,
                              trace_ratio=trace_ratio, trace_limit=.30,
                              trace_decision=decision(trace_ratio, .30),
                              central_ratio=contrast_ratio, central_limit=.60,
                              central_decision=decision(contrast_ratio, .60)))


def format_summary(result):
    print("  p      permutation ± SE         BFS ± SE")
    a, b = result["statistics"].values()
    for i, p in enumerate(PROBABILITIES):
        print(f"{p:.2f}     {a['mean'][i]:.5f} ± {a['pooled_standard_error'][i]:.5f}"
              f"     {b['mean'][i]:.5f} ± {b['pooled_standard_error'][i]:.5f}")
    print(json.dumps(result["protocol"], ensure_ascii=False))
    print("SE = standard error across independent batches. See JSON for full covariance.")


def timing(config):
    elapsed = {"permutation": 0.0, "bfs": 0.0}
    neighbors = adjacency(config["side"])
    for batch in range(config["batches"]):
        arms = list(elapsed)
        if batch % 2:
            arms.reverse()
        for arm in arms:
            start = perf_counter()
            if arm == "bfs":
                bfs_batch(config, batch)
            else:
                nz_batch(config, batch, neighbors)
            elapsed[arm] += perf_counter()-start
    return dict(config=config, python=platform.python_version(), machine=platform.machine(),
                elapsed_seconds=elapsed, scope="sampling kernels only; excludes setup, IO and analysis")


def write_result(path, data):
    if path is None:
        print(json.dumps(data, indent=2, allow_nan=False))
        return
    with path.open("x", encoding="utf-8") as out:
        json.dump(data, out, separators=(",", ":"), allow_nan=False)
        out.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("run", "generate independent batches and raw sufficient statistics"),
                            ("time", "measure sampling-kernel wall time separately")):
        sub = commands.add_parser(name, help=help_text)
        for key, value in DEFAULTS.items():
            sub.add_argument("--"+key, type=int, default=value)
        sub.add_argument("--out", type=Path, required=name == "run", help="new JSON file")
    sub = commands.add_parser("analyze", help="recompute curves and uncertainty from a raw run")
    sub.add_argument("raw", type=Path)
    sub.add_argument("--out", type=Path, help="save complete statistics to a new JSON file")
    sub = commands.add_parser("exact", help="enumerate all occupancy masks on a tiny grid")
    sub.add_argument("--side", type=int, default=3, choices=range(1, 5))
    sub.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.out is not None and args.out.exists():
            raise ValueError(f"output exists: {args.out}")
        if args.command == "analyze":
            with args.raw.open(encoding="utf-8") as source:
                result = analyze(json.load(source))
            if args.out is not None:
                write_result(args.out, result)
            format_summary(result)
        elif args.command == "exact":
            write_result(args.out, exact_curves(args.side, PROBABILITIES))
        else:
            config = configuration(**{key: getattr(args, key) for key in DEFAULTS})
            result = simulate(config) if args.command == "run" else timing(config)
            write_result(args.out, result)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
