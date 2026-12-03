"""Reproduce the frozen conditional sampling experiment with Python alone."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
import random

from lastbed import Profile, bounds


def draw(seed, n, split, end, rates, base=0):
    """Inverse of the actual normalized intensity, independent of Profile.inverse."""
    rng = random.Random(seed)
    left_mass = (split - base) * rates[0]
    total = left_mass + (end - split) * rates[1]
    heights = []
    for _ in range(n):
        mass = rng.random() * total
        z = (base + mass / rates[0] if mass < left_mass
             else split + (mass - left_mass) / rates[1])
        heights.append(z)
    return heights


def wilson(k, n):
    z = 1.959963984540054
    p = k / n
    den = 1 + z*z/n
    center = (p + z*z/(2*n)) / den
    radius = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return center-radius, center+radius


def analytic(n, q, base, split, end, recovery, assumed):
    # Boundary in the assumed effort coordinate; F_true(cut)^n is the miss probability.
    left, right = split-base, end-split
    target = q * (left*assumed[0] + right*assumed[1])
    dz = min(left, target / assumed[0])
    tail_z = max(0, target - left*assumed[0]) / assumed[1]
    f = (dz*recovery[0] + tail_z*recovery[1]) / (left*recovery[0] + right*recovery[1])
    return 1 - f**n


def run(cfg, dest):
    dest.mkdir(parents=True, exist_ok=True)
    base, split, end, top = [cfg[k+"_m"] for k in ("base", "split", "truth", "top")]
    repeats = cfg["repeats"]
    results, failures = [], []
    # Full replicate sufficient statistic, with deterministic gzip header for hashing.
    with (dest/"maxima.csv.gz").open("wb") as file, gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as gz, io.TextIOWrapper(gz, newline="") as raw:
        raw_writer = csv.writer(raw, lineterminator="\n")
        raw_writer.writerow(["scenario", "n", "seed", "highest_m"])
        for si, scenario in enumerate(cfg["scenarios"]):
            a, b = scenario["effort"]
            recovery = [e*p for e, p in zip(scenario["effort"], scenario["preservation"])]
            profile = Profile(((base, split, a), (split, top, b)))
            for ni, n in enumerate(cfg["counts"]):
                counters = {m: [0, 0, 0.0] for m in ("metres", "effort")}
                bias_sum, saved_miss = 0.0, False
                for i in range(repeats):
                    seed = cfg["seed"] + (si * len(cfg["counts"]) + ni) * repeats + i
                    heights = draw(seed, n, split, end, recovery, base)
                    highest = max(heights)
                    raw_writer.writerow([scenario["name"], n, seed, highest])
                    limits = bounds(profile, n, highest, cfg["alpha"])
                    bias_sum += highest - end
                    for method, interval in limits.items():
                        upper = interval["to_m"]
                        tally = counters[method]
                        tally[0] += upper is None or upper >= end
                        tally[1] += upper is None
                        if upper is not None:
                            tally[2] += upper - highest
                    if not saved_miss and limits["effort"]["to_m"] is not None and limits["effort"]["to_m"] < end:
                        failures.append(dict(scenario=scenario["name"], n=n, seed=seed,
                                             heights_m=heights, upper=limits, truth_m=end))
                        saved_miss = True
                for method, (hits, beyond, width) in counters.items():
                    theoretical = analytic(n, cfg["alpha"]**(1/n), base, split, end, recovery,
                                           [1,1] if method == "metres" else [a,b])
                    lo, hi = wilson(hits, repeats)
                    finite = repeats - beyond
                    finite_hits = hits - beyond  # Every open interval covers this in-window truth.
                    results.append(dict(scenario=scenario["name"], n=n, method=method, repeats=repeats,
                                        covered=hits, coverage=hits/repeats, ci_low=lo, ci_high=hi,
                                        exact=theoretical, outside=beyond, outside_fraction=beyond/repeats,
                                        finite=finite, finite_fraction=finite/repeats, finite_covered=finite_hits,
                                        finite_conditional_coverage=finite_hits/finite if finite else "",
                                        mean_finite_width_m=width/finite if finite else "",
                                        mean_last_bias_m=bias_sum/repeats))
    with (dest/"coverage.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    (dest/"counterexamples.json").write_text(json.dumps(failures, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).parent/"data/scenarios.json")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run(json.loads(args.config.read_text()), args.out)
