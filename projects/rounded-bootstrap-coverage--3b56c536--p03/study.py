"""Paired finite-sample study of confidence intervals from rounded instruments."""
import argparse
import csv
import gzip
import io
import json
import math
import random
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from statistics import fmean, stdev
from tempfile import TemporaryDirectory


METHODS = ("percentile", "sign", "sign_half_bin")
HALF = Fraction(1, 2)


def median_cdf_count(n, j):
    """Number of equiprobable resamples whose median is at most rank j."""
    return sum(math.comb(n, k) * j**k * (n-j)**(n-k)
               for k in range(n//2 + 1, n+1))


def bootstrap_rank(n, numerator):
    # First rank whose conditional median CDF is >= numerator / 40.
    lo, hi = 1, n
    while lo < hi:
        mid = (lo + hi)//2
        if 40 * median_cdf_count(n, mid) >= numerator * n**n:
            hi = mid
        else:
            lo = mid + 1
    return lo


@lru_cache(maxsize=None)
def interval_ranks(n):
    boot = (bootstrap_rank(n, 1), bootstrap_rank(n, 39))
    k = 1
    tail = 1
    while 40 * (tail + math.comb(n, k)) <= 2**n:
        tail += math.comb(n, k)
        k += 1
    return boot, (k, n + 1 - k)


@dataclass(frozen=True)
class Grid:
    width: Fraction
    phase: Fraction

    @property
    def offset(self):
        return self.phase * self.width

    def index(self, x):
        # The sample is continuous. At an exact tie, the upper bin receives x.
        return math.floor(x / self.width - self.phase + HALF)

    def center(self, index):
        return (index + self.phase) * self.width

    def lower_median(self, latent):
        if not self.width:
            return latent
        # When the latent median is exactly at a bin edge, the lower center
        # already has cumulative probability 0.5.
        return self.center(math.ceil(latent / self.width - self.phase - HALF))


def number(value):
    """Shortest round-trippable binary64 display of a numeric CSV endpoint."""
    return repr(float(value))


def outcome(lo, hi, latent, rounded):
    return (lo, hi, int(lo <= latent <= hi), int(lo <= rounded <= hi))


def trial(n, draws, latent, grid):
    boot_ranks, sign_ranks = interval_ranks(n)
    rounded = grid.lower_median(latent)
    if grid.width:
        indices = [grid.index(x) for x in draws]
        duplicate_fraction = 1 - len(set(indices)) / n
        def at(rank):
            return grid.center(indices[rank - 1])
    else:
        duplicate_fraction = 1 - len(set(draws)) / n
        def at(rank):
            return draws[rank - 1]
    blo, bhi = (at(i) for i in boot_ranks)
    slo, shi = (at(i) for i in sign_ranks)
    radius = grid.width / 2
    bounds = [(blo, bhi), (slo, shi), (slo - radius, shi + radius)]
    return duplicate_fraction, [outcome(lo, hi, latent, rounded) for lo, hi in bounds]


@dataclass
class Accumulator:
    widths: list = field(default_factory=list)
    differences: list = field(default_factory=list)
    tie_sum: float = 0.0
    latent_hits: int = 0
    rounded_hits: int = 0
    collapsed: int = 0

    def add(self, result, raw_hit, duplicates):
        lo, hi, latent_hit, rounded_hit = result
        self.widths.append(float(hi - lo))
        self.differences.append(raw_hit - latent_hit)
        self.tie_sum += duplicates
        self.latent_hits += latent_hit
        self.rounded_hits += rounded_hit
        self.collapsed += int(lo == hi)

    def summary(self):
        m = len(self.widths)
        latent, rounded = self.latent_hits/m, self.rounded_hits/m
        difference = fmean(self.differences)
        se = stdev(self.differences) / math.sqrt(m)
        return {
            "replicates": m,
            "latent_coverage": latent, "latent_mcse": math.sqrt(latent*(1-latent)/m),
            "rounded_coverage": rounded, "rounded_mcse": math.sqrt(rounded*(1-rounded)/m),
            "mean_width": fmean(self.widths), "mean_duplicate_fraction": self.tie_sum/m,
            "collapse_rate": self.collapsed/m, "raw_minus_observed": difference,
            "paired_se": se, "paired_low": difference-1.96*se, "paired_high": difference+1.96*se,
        }


def draw_sample(seed, n, location, scale):
    rng = random.Random(seed)
    # Sample before shifting so sub-ULP variation at the user-supplied location survives.
    return sorted(location + scale * Fraction.from_float(rng.gauss(0, 1)) for _ in range(n))


def write_experiment(directory, ns, widths, phases, reps, seed, location, scale):
    # Every cell has a raw baseline even when the user requests only positive widths.
    grids = [Grid(Fraction(0), Fraction(0))]
    grids.extend(Grid(w, a) for w in dict.fromkeys(widths) if w for a in dict.fromkeys(phases))
    config = {"model": "IID normal", "location": str(location), "scale": str(scale),
              "sizes": ns, "widths": [str(w) for w in widths], "phases": [str(a) for a in phases],
              "replicates": reps, "seed": seed, "confidence": 0.95,
              "python": sys.version.split()[0]}
    (directory/"config.json").write_text(json.dumps(config, indent=2) + "\n")
    totals = defaultdict(Accumulator)
    header = ["n", "replicate", "trial_seed", "width", "phase", "offset", "latent_median",
              "rounded_lower_median", "duplicate_fraction", "method", "lo", "hi",
              "covers_latent", "covers_rounded", "lo_exact", "hi_exact", "latent_exact", "rounded_exact"]
    with (directory/"trials.csv.gz").open("wb") as binary:
        with gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                for n in ns:
                    for replicate in range(reps):
                        trial_seed = f"rounded-v1/{seed}/{n}/{replicate}"
                        draws = draw_sample(trial_seed, n, location, scale)
                        for grid in grids:
                            duplicates, results = trial(n, draws, location, grid)
                            if not grid.width:
                                raw_hits = [item[2] for item in results]
                            for method, result, raw_hit in zip(METHODS, results, raw_hits):
                                lo, hi, latent_hit, rounded_hit = result
                                totals[n, grid, method].add(result, raw_hit, duplicates)
                                writer.writerow([n, replicate, trial_seed, number(grid.width),
                                                 number(grid.phase), number(grid.offset), number(location),
                                                 number(grid.lower_median(location)), number(duplicates),
                                                 method, number(lo), number(hi), latent_hit, rounded_hit,
                                                 str(lo), str(hi), str(location), str(grid.lower_median(location))])
    with (directory/"summary.csv").open("w", newline="") as stream:
        writer = None
        for (n, grid, method), total in totals.items():
            row = {"n": n, "width": number(grid.width), "phase": number(grid.phase),
                   "offset": number(grid.offset), "latent_median": number(location),
                   "rounded_lower_median": number(grid.lower_median(location)), "method": method,
                   **total.summary()}
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=row)
                writer.writeheader()
            writer.writerow(row)


def decimal_arg(raw):
    try:
        value = Fraction(raw)
        if not math.isfinite(float(value)) or value and float(value) == 0:
            raise ValueError()
        return value
    except (OverflowError, ValueError, ZeroDivisionError):
        raise argparse.ArgumentTypeError("expected a finite, representable number")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sizes", nargs="+", type=int, default=[15, 51], help="odd sample sizes, 7 to 201")
    cli.add_argument("--widths", nargs="+", type=decimal_arg, default=list(map(Fraction, ("0", ".5", "1", "2"))),
                     help="measurement bin widths; the raw baseline is always included")
    cli.add_argument("--phases", nargs="+", type=decimal_arg, default=[Fraction(0), Fraction(1, 5)],
                     help="grid center offset as a fraction of width, 0 <= phase < 1")
    cli.add_argument("--location", type=decimal_arg, default=Fraction(0), help="normal mean and median")
    cli.add_argument("--scale", type=decimal_arg, default=Fraction(1), help="positive normal standard deviation")
    cli.add_argument("--replicates", type=int, default=1000)
    cli.add_argument("--seed", type=int, default=20261201)
    cli.add_argument("--out", type=Path, required=True, help="new results directory")
    a = cli.parse_args()
    if any(n % 2 == 0 or not 7 <= n <= 201 for n in a.sizes):
        cli.error("each sample size must be odd and between 7 and 201")
    if min(a.widths) < 0 or min(a.phases) < 0 or max(a.phases) >= 1:
        cli.error("widths must be nonnegative and phases must be in [0, 1)")
    if a.replicates < 2 or a.scale <= 0:
        cli.error("at least 2 replicates and a positive scale are required")
    if a.out.exists():
        cli.error("output directory already exists; choose a new path")
    # Stage complete results together; don't leave half-written data at the public path.
    try:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=a.out.parent) as tmp:
            staging = Path(tmp)/"experiment"
            staging.mkdir()
            write_experiment(staging, list(dict.fromkeys(a.sizes)), a.widths, a.phases,
                             a.replicates, a.seed, a.location, a.scale)
            staging.rename(a.out)
    except (ArithmeticError, OSError, ValueError) as exc:
        cli.error(str(exc))
    print(f"Wrote {a.out} (config.json, summary.csv, trials.csv.gz)")


if __name__ == "__main__":
    main()
