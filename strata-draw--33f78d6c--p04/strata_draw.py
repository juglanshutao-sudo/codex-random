"""Compare four sampling designs on known finite populations. Python standard library."""
import argparse
import csv
import gzip
import hashlib
import heapq
import io
import json
import math
import platform
import random
import statistics as stats
from contextlib import contextmanager
from pathlib import Path

SIZES = (480, 360, 240, 120)
OUTCOMES = ("location", "dispersion", "rare")
LABELS = ("clean", "shuffled")
METHODS = ("srs", "proportional", "pilot", "oracle")
BUDGETS = (48, 192)
N = sum(SIZES)
PILOT = 4
RAW = ("outcome", "labels", "budget", "method", "rep", "truth", "estimate",
       "exact_srs_mse", "pilot_n", "main_alloc", "pilot_events", "fallback")


def stream(*parts):
    key = json.dumps(parts, separators=(",", ":")).encode()
    return random.Random(int.from_bytes(hashlib.sha256(key).digest(), "big"))


def population(seed):
    labels, values = [], {k: [] for k in OUTCOMES}
    for h, size in enumerate(SIZES):
        rng = stream("outcomes", seed, h)
        draws = [rng.gauss(0, 1) for _ in range(size)]
        center, spread = stats.mean(draws), stats.stdev(draws)
        z = [(x - center) / spread for x in draws]
        labels.extend([h] * size)
        values["location"].extend(3 * h + x for x in z)
        values["dispersion"].extend((0.25, 0.5, 2, 8)[h] * x for x in z)
        events = set(rng.sample(range(size), 6)) if h == 3 else set()
        values["rare"].extend(int(i in events) for i in range(size))
    rng = stream("labels", seed)
    subset = rng.sample(range(N), N // 2)
    shuffled = labels.copy()
    original = [labels[i] for i in subset]
    rng.shuffle(original)
    for i, label in zip(subset, original):
        shuffled[i] = label
    return values, {"clean": labels, "shuffled": shuffled}


def allocate(sizes, spreads, n):
    """Exact integer minimizer of sum (size * spread)^2 / draws, minimum one."""
    if len(sizes) != len(spreads) or not len(sizes) <= n <= sum(sizes):
        raise ValueError("infeasible allocation")
    counts = [1] * len(sizes)
    importance = [(size * spread) ** 2 for size, spread in zip(sizes, spreads)]
    queue = []

    def insert(h):
        m = counts[h]
        if m < sizes[h]:
            # In zero-gain ties distribute seats in proportion to remaining scale.
            heapq.heappush(queue, (-importance[h] / (m * (m + 1)), m / sizes[h], h))

    for h in range(len(sizes)):
        insert(h)
    for _ in range(n - len(sizes)):
        _, _, h = heapq.heappop(queue)
        counts[h] += 1
        insert(h)
    return counts


def strat_variance(groups, counts):
    size = sum(map(len, groups))
    return sum((len(g) / size) ** 2 * (1 / n - 1 / len(g)) * stats.variance(g)
               for g, n in zip(groups, counts))


def pilot_draw(groups, budget, rng):
    pilots, remainder = [], []
    for group in groups:
        chosen = set(rng.sample(range(len(group)), PILOT))
        pilots.append([group[i] for i in sorted(chosen)])
        remainder.append([v for i, v in enumerate(group) if i not in chosen])
    spreads = [stats.stdev(p) for p in pilots]
    fallback = not any(spreads)
    if fallback:
        spreads = [1.0] * len(groups)
    remaining_n = budget - PILOT * len(groups)
    counts = allocate([len(g) for g in remainder], spreads, remaining_n)
    # Conditional on pilot, each remaining stratum total has an unbiased estimate.
    measured = sum(map(sum, pilots))
    expanded = sum(len(g) * stats.fmean(rng.sample(g, n)) for g, n in zip(remainder, counts))
    return (measured + expanded) / sum(map(len, groups)), counts, measured, fallback


@contextmanager
def gzip_csv(path):
    with path.open("wb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as z:
        with io.TextIOWrapper(z, newline="", encoding="utf-8") as out:
            yield csv.writer(out, lineterminator="\n")


def readme_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def run(out, seed, reps):
    out.mkdir(parents=True, exist_ok=True)
    values, layouts = population(seed)
    readme_csv(out / "census.csv", ("id", *LABELS, *OUTCOMES),
               zip(range(N), *layouts.values(), *values.values()))
    exact = []
    with gzip_csv(out / "draws.csv.gz") as raw:
        raw.writerow(RAW)
        for outcome, y in values.items():
            truth, variance = stats.fmean(y), stats.variance(y)
            for labels, layout in layouts.items():
                groups = [[v for v, k in zip(y, layout) if h == k] for h in range(len(SIZES))]
                spreads = [stats.stdev(g) for g in groups]
                for budget in BUDGETS:
                    baseline = (1 / budget - 1 / N) * variance
                    fixed = {"proportional": allocate(SIZES, [1] * len(SIZES), budget),
                             "oracle": allocate(SIZES, spreads, budget)}
                    for method in METHODS:
                        if method == "srs":
                            exact.append((outcome, labels, budget, method, baseline, 1.0))
                        if method in fixed:
                            v = strat_variance(groups, fixed[method])
                            exact.append((outcome, labels, budget, method, v, v / baseline))
                        rng = stream("design", seed, outcome, labels, budget, method)
                        for rep in range(reps):
                            pilot_events, fallback, pilot_n = "", "", 0
                            if method == "srs":
                                counts = [budget]
                                estimate = stats.fmean(rng.sample(y, budget))
                            elif method in fixed:
                                counts = fixed[method]
                                estimate = sum(len(g) * stats.fmean(rng.sample(g, n))
                                               for g, n in zip(groups, counts)) / N
                            else:
                                estimate, counts, pilot_sum, used_fallback = pilot_draw(groups, budget, rng)
                                pilot_events = int(pilot_sum) if outcome == "rare" else ""
                                fallback, pilot_n = int(used_fallback), PILOT * len(SIZES)
                            raw.writerow((outcome, labels, budget, method, rep, truth, estimate, baseline,
                                          pilot_n, "/".join(map(str, counts)), pilot_events, fallback))
    readme_csv(out / "exact.csv", ["outcome", "labels", "budget", "method", "design_mse", "ratio"], exact)
    meta = {"seed": seed, "reps_per_cell_and_method": reps, "python": platform.python_version(),
            "n_population": N, "stratum_sizes": SIZES, "budgets": BUDGETS, "pilot_per_stratum": PILOT,
            "shuffled_fraction_selected": 0.5,
            "shuffled_fraction_changed": sum(a != b for a, b in zip(*layouts.values())) / N,
            "rows": len(OUTCOMES) * len(LABELS) * len(BUDGETS) * len(METHODS) * reps}
    (out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
    summarize(out)
    print(f"{meta['rows']} draws, {out / 'summary.csv'}")


def summarize(out):
    cells = {}
    with gzip.open(out / "draws.csv.gz", "rt", newline="") as f:
        for r in csv.DictReader(f):
            key = r["outcome"], r["labels"], int(r["budget"]), r["method"]
            errors, ratios, misses, zeros = cells.setdefault(key, ([], [], [], []))
            error = float(r["estimate"]) - float(r["truth"])
            errors.append(error)
            ratios.append(error ** 2 / float(r["exact_srs_mse"]))
            if r["pilot_events"]:
                misses.append(float(r["pilot_events"]) == 0)
            if r["fallback"]:
                zeros.append(int(r["fallback"]))
    rows = []
    for key, (errors, ratios, misses, zeros) in cells.items():
        mean_ratio = stats.fmean(ratios)
        se = stats.stdev(ratios) / math.sqrt(len(ratios))
        rows.append((*key, len(errors), stats.fmean(errors), stats.stdev(errors) / math.sqrt(len(errors)),
                     stats.fmean(x*x for x in errors), mean_ratio, se,
                     max(0, mean_ratio - 1.96*se), mean_ratio + 1.96*se,
                     stats.fmean(misses) if misses else "", stats.fmean(zeros) if zeros else ""))
    readme_csv(out / "summary.csv",
               ("outcome", "labels", "budget", "method", "reps", "bias", "bias_mcse", "mse", "ratio",
                "ratio_mcse", "ratio_lo95", "ratio_hi95", "pilot_miss_rate", "all_sd_zero_rate"), rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sim = commands.add_parser("run", help="build populations, collect draws and summarize")
    sim.add_argument("--seed", type=int, default=20261201)
    sim.add_argument("--reps", type=int, default=1200)
    for sub in (sim, commands.add_parser("summarize", help="recompute summary from recorded draws")):
        sub.add_argument("--out", type=Path, required=True, help="experiment output directory")
    args = parser.parse_args()
    if args.command == "run":
        if args.reps < 2:
            parser.error("at least 2 replications are required to estimate Monte Carlo errors")
        run(args.out, args.seed, args.reps)
    else:
        summarize(args.out)


if __name__ == "__main__":
    main()
