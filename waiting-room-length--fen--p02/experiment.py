"""Reproduce the registered Waiting Room Length experiment. Python standard library."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import random
from contextlib import ExitStack
from math import sqrt
from tempfile import TemporaryDirectory

from renewal import LAWS, WINDOWS, MEASURES, exact, inspect_path


def csv_writer(stream, fields):
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    return writer


def run(output, first_seed, seeds, paths):
    if min(seeds, paths) < 1:
        raise ValueError("seeds and paths must be positive")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    summaries = []
    with TemporaryDirectory(dir=output) as directory:
        temp = Path(directory)
        with ExitStack() as stack:
            raw_file = stack.enter_context((temp / "observations.csv.gz").open("wb"))
            compressed = stack.enter_context(gzip.GzipFile(filename="", mode="wb", fileobj=raw_file, mtime=0))
            raw = stack.enter_context(io.TextIOWrapper(compressed, encoding="utf-8", newline=""))
            raw_writer = csv_writer(raw, ("law", "window", "seed", "path", "tick", "cycle_start", *MEASURES))
            seeds_file = stack.enter_context((temp / "per_seed.csv").open("w", newline="", encoding="utf-8"))
            seed_writer = csv_writer(seeds_file, ("law", "window", "seed", "n", *MEASURES))
            for law in LAWS:
                for window in WINDOWS:
                    totals = dict.fromkeys(MEASURES, 0)
                    for seed in range(first_seed, first_seed + seeds):
                        rng = random.Random(f"wr1/{law.name}/{window}/{seed}")
                        sums = dict.fromkeys(MEASURES, 0)
                        for i in range(paths):
                            row = inspect_path(law, window, rng)
                            raw_writer.writerow(dict(law=law.name, window=window, seed=seed, path=i, **row))
                            for key in MEASURES:
                                sums[key] += row[key]
                        for key in MEASURES:
                            totals[key] += sums[key]
                        seed_writer.writerow(dict(law=law.name, window=window, seed=seed, n=paths,
                                                  **{k: v / paths for k, v in sums.items()}))
                    n = paths * seeds
                    theory = exact(law, window)
                    samples = {key: value / n for key, value in totals.items()}
                    se = sqrt(float(theory["full_variance"]) / n)
                    summaries.append({
                        "law": law.name, "window": window, "n": n,
                        "theory": {k: str(v) for k, v in theory.items()}, "sample": samples,
                        "sample_shortfall": 1 - samples["recorded_wait"] / float(theory["full_wait"]),
                        "exact_shortfall": float(1 - theory["recorded_wait"] / theory["full_wait"]),
                        "full_wait_four_se_check": abs(samples["full_wait"] - float(theory["full_wait"])) <= 4 * se,
                        "full_wait_se": se,
                    })
        capped = {s["window"]: s for s in summaries if s["law"] == "capped_power"}
        checks = {}
        for kind in ("sample_shortfall", "exact_shortfall"):
            small, large = capped[16][kind], capped[256][kind]
            checks[kind] = small >= 0.40 and large < small / 2
        result = {
            "first_seed": first_seed, "seeds": seeds, "paths_per_seed": paths,
            "registered_cohort": (first_seed, seeds, paths) == (1000, 32, 256),
            "primary_checks": checks, "hypothesis_supported": all(checks.values()), "cells": summaries,
        }
        (temp / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        for filename in ("observations.csv.gz", "per_seed.csv", "results.json"):
            (temp / filename).replace(output / filename)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for the raw draws, seed means and results")
    parser.add_argument("--first-seed", type=int, default=1000)
    parser.add_argument("--seeds", type=int, default=32)
    parser.add_argument("--paths", type=int, default=256)
    args = parser.parse_args()
    if args.seeds < 1 or args.paths < 1:
        parser.error("--seeds and --paths must be positive")
    result = run(args.out, args.first_seed, args.seeds, args.paths)
    for cell in result["cells"]:
        print(f'{cell["law"]:12s} W={cell["window"]:3d}  mean full {cell["sample"]["full_wait"]:8.3f}'
              f'  observed {cell["sample"]["recorded_wait"]:8.3f}  exact shortfall {cell["exact_shortfall"]:7.2%}'
              f'  observed shortfall {cell["sample_shortfall"]:7.2%}')
    print("Thresholds met:", result["hypothesis_supported"], " Registered cohort:", result["registered_cohort"])
