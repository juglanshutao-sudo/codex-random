"""Run the preregistered factorial experiment and save every survey as compressed CSV."""
import argparse
import csv
import gzip
import io
from pathlib import Path

from quadrat import (BOUNDARIES, DESIGNS, PATTERNS, choose_plots, make_map,
                     occupancy_counts, rng_for, survey)


SEED = 618273
MARGINS = ("homogeneous", "heavy")
ESTIMATORS = ("observed", "jack1", "chao2")
PLOTS = (4, 16, 64)


def regimes():
    for boundary in BOUNDARIES:
        for pattern in PATTERNS:
            if boundary == "fixed" and pattern not in ("patch3", "patch5"):
                continue
            for margin in MARGINS:
                yield boundary, pattern, margin


def rows(maps, reps, seed):
    for regime, (boundary, pattern, margin) in enumerate(regimes()):
        counts = occupancy_counts(margin)
        for map_id in range(maps):
            field = make_map(32, counts, pattern, boundary, rng_for(seed, 0, regime, map_id))
            totals = field.sum(axis=0)
            if totals.tolist() != counts.tolist():
                raise RuntimeError("map margins changed")
            for plots in PLOTS:
                for rep in range(reps):
                    for design_id, design in enumerate(DESIGNS):
                        rng = rng_for(seed, 1, regime, map_id, plots, rep, design_id)
                        sites = choose_plots(32, plots, design, boundary, rng)
                        result = survey(field, 32, sites, boundary, totals)
                        row = dict(base_seed=seed, regime=regime, boundary=boundary,
                                   pattern=pattern, margin=margin, map_id=map_id,
                                   plots=plots, rep=rep, design=design,
                                   sites=" ".join(map(str, sites)), **result)
                        for estimator in ESTIMATORS:
                            signed = result[estimator] - result["truth"]
                            row[estimator + "_error"] = signed
                            row[estimator + "_ae"] = abs(signed)
                            row[estimator + "_are"] = abs(signed) / result["truth"]
                        yield row


def run(output, maps, reps, seed):
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("wb") as f, gzip.GzipFile(fileobj=f, mode="wb", filename="", mtime=0) as z:
        with io.TextIOWrapper(z, encoding="utf-8", newline="") as stream:
            writer = None
            for i, row in enumerate(rows(maps, reps, seed), start=1):
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
    print(f"{maps} maps per regime x {len(list(regimes()))} regimes, {i:,} survey records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maps", type=int, default=32)
    parser.add_argument("--reps", type=int, default=4)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path, default=Path("evidence/surveys.csv.gz"))
    args = parser.parse_args()
    if min(args.maps, args.reps) < 1 or args.seed < 0:
        parser.error("require positive maps/reps and a nonnegative seed")
    run(args.output, args.maps, args.reps, args.seed)
