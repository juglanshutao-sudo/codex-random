"""Descriptive sparse follow-up sensitivity analysis at horizon five."""
import argparse
import math
import random
import statistics as st
import tempfile
from collections import defaultdict
from pathlib import Path

from clocks import BEARING_RATE, LOSS_RATE, SCENARIOS, curve, exact, simulate
from study import csv_output

SIZE = 48
REPLICATES = 2048
RETENTION = (1.0, .25, .10, 0.0)
HORIZON = 5
EARLY_CAP = 2.0
BASE_SEED = 3100000
ALLOCATION_SEED = 3200000


def allocation(observations, uniforms, retained):
    # Exits at the administrative cap count as observed events.
    return [(EARLY_CAP, 0) if t > EARLY_CAP and u >= retained else (t, cause)
            for (t, cause), u in zip(observations, uniforms, strict=True)]


def risk_benchmark(size, retained):
    controller, _ = SCENARIOS["strong"]
    p = retained * math.exp(-(BEARING_RATE + controller + LOSS_RATE) * HORIZON)
    return size * p, (1 - p) ** size


def run(directory):
    points = defaultdict(list)
    with csv_output(directory / "base.csv.gz", ("replicate", "unit", "base_exit", "cause",
                                                "allocation_uniform")) as raw, \
         csv_output(directory / "endpoints.csv.gz", ("replicate", "retained", "at_risk",
                                                     "aj", "one_minus_km")) as out:
        for replicate in range(REPLICATES):
            observations = simulate("strong", BASE_SEED + replicate, SIZE)
            rng = random.Random(ALLOCATION_SEED + replicate)
            uniforms = [rng.random() for _ in observations]
            raw.writerows((replicate, i, t, c, uniforms[i]) for i, (t,c) in enumerate(observations))
            for q in RETENTION:
                point = curve(allocation(observations, uniforms, q)).at(HORIZON)
                points[q].append(point)
                out.writerow((replicate, q, point.risk, point.aj, point.net))
    truth = exact(BEARING_RATE, SCENARIOS["strong"][0], HORIZON)
    header = ("retained", "fleets", "risk_mean", "risk_expected", "empty_fleets",
              "empty_fraction", "empty_probability", "aj_supported", "km_supported",
              "aj_zero_risk_tail", "km_zero_risk_tail", "available_aj_bias", "available_aj_rmse")
    with csv_output(directory / "summary.csv", header) as out:
        for q, sample in points.items():
            empty = sum(p.risk == 0 for p in sample)
            aj_errors = [p.aj - truth for p in sample if p.aj is not None]
            mean_risk, prob_empty = risk_benchmark(SIZE, q)
            out.writerow((q, len(sample), st.fmean(p.risk for p in sample), mean_risk, empty,
                          empty / len(sample), prob_empty, len(aj_errors),
                          sum(p.net is not None for p in sample),
                          sum(p.risk == 0 and p.aj is not None for p in sample),
                          sum(p.risk == 0 and p.net is not None for p in sample),
                          st.fmean(aj_errors) if aj_errors else None,
                          math.sqrt(st.fmean(e*e for e in aj_errors)) if aj_errors else None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new destination directory")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("destination already exists")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        dest = Path(tmp) / "run"
        dest.mkdir()
        run(dest)
        dest.rename(args.output)
    print((args.output / "summary.csv").read_text(), end="")


if __name__ == "__main__":
    main()
