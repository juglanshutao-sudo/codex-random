"""Benchmark full weight-table replacement plus draws; all tables are audited."""
import argparse
import csv
import json
import platform
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
from statistics import median

from sampling import Alias, Cumulative, audit, expected_bisections

MASTER = 20261201
SIZES = (16, 256, 4096)
DRAWS = (1, 32, 512, 8192, 32768)
SHAPES = ("dense", "sparse")
REPEATS = 7
SNAPSHOTS = 4


def bank(n, shape, seed):
    rng = random.Random(seed)
    versions = []
    for _ in range(SNAPSHOTS):
        if shape == "dense":
            weights = [rng.randint(1, 100) for _ in range(n)]
        else:
            weights = [0] * n
            for i in rng.sample(range(n), max(1, n // 16)):
                weights[i] = rng.randint(1, 100)
        versions.append(weights)
    return versions


def elapsed(cls, versions, draws, cycles, seed):
    rng = random.Random(seed)
    checksum = 0
    randrange = rng.randrange
    start = time.process_time_ns()
    for _ in range(cycles):
        for weights in versions:
            table = cls(weights)
            decode, bound = table.decode, table.tickets
            for _ in range(draws):
                checksum += decode(randrange(bound))
    return time.process_time_ns() - start, checksum


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, strict=True))


def validate_preregistered(rows):
    """Validate cohort identity and positive paired timings before any H1 report."""
    expected = {(n, shape, draws, rep) for n in SIZES for shape in SHAPES
                for draws in DRAWS for rep in range(REPEATS)}
    seen = set()
    for line, row in enumerate(rows, start=2):
        try:
            n, shape = int(row["n"]), row["shape"]
            draws, rep = int(row["draws"]), int(row["rep"])
            key = (n, shape, draws, rep)
            if key not in expected:
                raise ValueError(f"unregistered observation {key}")
            if key in seen:
                raise ValueError(f"duplicate observation {key}")
            shape_index = SHAPES.index(shape)
            seed = MASTER + n * 1000 + shape_index * 100 + rep
            epochs = SNAPSHOTS * max(1, 4096 // (n + draws))
            alias_first = (rep + DRAWS.index(draws) + shape_index) % 2
            if (int(row["weight_seed"]), int(row["draw_seed"])) != (seed, seed * 65537 + draws):
                raise ValueError("seed differs from registered pair")
            if int(row["epochs"]) != epochs or row["first"] != ("Alias" if alias_first else "Cumulative"):
                raise ValueError("epoch count or method order differs from design")
            if min(int(row["cdf_ns"]), int(row["alias_ns"])) <= 0:
                raise ValueError("paired durations must be positive")
            limit = epochs * draws * (n - 1)
            for column in ("cdf_checksum", "alias_checksum"):
                if not 0 <= int(row[column]) <= limit:
                    raise ValueError("out-of-range sample checksum")
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"line {line}: {exc}") from exc
        seen.add(key)
    if seen != expected:
        raise ValueError(f"missing {len(expected - seen)} of {len(expected)} registered observations")


def summarize(raw):
    groups = defaultdict(list)
    for r in raw:
        key = (int(r["n"]), r["shape"], int(r["draws"]))
        groups[key].append(int(r["cdf_ns"]) / int(r["alias_ns"]))
    summary = []
    for (n, shape, draws), ratios in sorted(groups.items()):
        wins = sum(x > 1 for x in ratios)
        losses = sum(x < 1 for x in ratios)
        mid = median(ratios)
        verdict = "alias" if wins >= 5 and mid > 1 else "cdf" if losses >= 5 and mid < 1 else "unclear"
        summary.append(dict(n=n, shape=shape, draws=draws, pairs=len(ratios),
                            alias_wins=wins, median_ratio=round(mid, 5),
                            min_ratio=round(min(ratios), 5), max_ratio=round(max(ratios), 5),
                            verdict=verdict))
    return summary


def describe(summary):
    print("n      weights    smallest tested sustained alias win (draws/rebuild)")
    for n, shape in sorted({(r["n"], r["shape"]) for r in summary}):
        sustained = None
        for row in reversed([r for r in summary if (r["n"], r["shape"]) == (n, shape)]):
            if row["verdict"] != "alias":
                break
            sustained = row["draws"]
        print(f"{n:<6} {shape:10} {sustained if sustained else 'none'}")
    endpoints = {r["draws"]: r["verdict"] for r in summary if (r["n"], r["shape"]) == (4096, "dense")}
    if 1 in endpoints and 32768 in endpoints:
        observed = (endpoints[1], endpoints[32768])
        label = ("supported in scope" if observed == ("cdf", "alias")
                 else "refuted" if observed[0] == "alias" or observed[1] == "cdf"
                 else "insufficient evidence")
        print("H1:", label, "endpoints:", *observed)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    raw, operations = [], []
    for n in SIZES:
        for shape_idx, shape in enumerate(SHAPES):
            for rep in range(REPEATS):
                seed = MASTER + n * 1000 + shape_idx * 100 + rep
                versions = bank(n, shape, seed)
                for epoch, weights in enumerate(versions):
                    cdf, alias = Cumulative(weights), Alias(weights)
                    audit(weights, cdf, alias)
                    operations.append(dict(n=n, shape=shape, rep=rep, version=epoch,
                                           weight_seed=seed, weight_sum=sum(weights),
                                           nonzero=sum(w > 0 for w in weights),
                                           cdf_prefix_adds=n - 1,
                                           alias_multiplications=n,
                                           alias_transfers=sum(cut < alias.total for cut in alias.cut),
                                           cdf_mean_comparisons=round(expected_bisections(weights, cdf), 8),
                                           alias_comparisons=1,
                                           alias_ticket_bits=(n * alias.total).bit_length(),
                                           cdf_ticket_bits=cdf.tickets.bit_length()))
                # Warm both paths before measuring the five reuse counts.
                for cls in (Alias, Cumulative):
                    elapsed(cls, versions, 16, 1, seed)
                draw_order = list(DRAWS)
                random.Random(seed).shuffle(draw_order)
                for draws in draw_order:
                    # Short trials cycle the same four replacement tables for timer resolution.
                    cycles = max(1, 4096 // (n + draws))
                    draw_seed = seed * 65537 + draws
                    order = (Alias, Cumulative) if (rep + DRAWS.index(draws) + shape_idx) % 2 else (Cumulative, Alias)
                    timed = {cls: elapsed(cls, versions, draws, cycles, draw_seed) for cls in order}
                    raw.append(dict(n=n, shape=shape, draws=draws, rep=rep, weight_seed=seed,
                                    draw_seed=draw_seed, epochs=len(versions) * cycles, first=order[0].__name__,
                                    cdf_ns=timed[Cumulative][0], alias_ns=timed[Alias][0],
                                    cdf_checksum=timed[Cumulative][1], alias_checksum=timed[Alias][1]))
    validate_preregistered(raw)
    save_csv(out / "paired.csv", raw)
    save_csv(out / "operations.csv", operations)
    summary = summarize(raw)
    save_csv(out / "summary.csv", summary)
    metadata = dict(python=sys.version, implementation=platform.python_implementation(),
                    platform=platform.platform(), machine=platform.machine(), seed=MASTER,
                    timer="process_time_ns", clock=vars(time.get_clock_info("process_time")),
                    audited_versions=len(operations), pairs=len(raw))
    (out / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    describe(summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("run-data"))
    parser.add_argument("--report", type=Path, metavar="PAIRED_CSV", help="summarize an existing run")
    args = parser.parse_args()
    if args.report:
        try:
            rows = read_csv(args.report)
            validate_preregistered(rows)
        except (csv.Error, OSError, UnicodeError, ValueError) as exc:
            parser.exit(2, f"invalid primary experiment: {exc}\n")
        describe(summarize(rows))
    else:
        run(args.out)


if __name__ == "__main__":
    main()
