"""Exact ten-rank joint laws and seeded sampling studies."""
import csv
import random
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from statistics import mean, stdev
from itertools import product
from math import sqrt

from mirror import crossing, lower_median, midpoint, midpoint_token, steps

EVENT = {"standard": (1,1,2,3,4,5,7,8,10,12), "early": (1,1,1,1,2,2,3,4,5,8)}
CENSOR = {"routine": (1,1,2,2,3,3,4,5,7,9), "extended": (2,3,4,4,5,6,7,8,9,11)}
MODES = ("independent", "positive", "negative")
PARAMS = ("event", "censor", "width", "mode")


def population(event, censor, width, mode):
    """Return 1,000 equiprobable ordered pairs with fixed margins."""
    def tick(t):
        return ((t + width - 1) // width) * width
    pairs = []
    for i, t in enumerate(EVENT[event]):
        for j, c in enumerate(CENSOR[censor]):
            if mode == "independent":
                weight = 10
            else:
                paired_rank = i if mode == "positive" else 9-i
                weight = 3 + 70 * (j == paired_rank)
            pairs.extend([(tick(t), tick(c))] * weight)
    return pairs


def observe(pairs):
    return [(min(t, c), "E" if t <= c else "C") for t, c in pairs]


def estimates(pairs):
    observed = observe(pairs)
    rows = steps(Counter(observed))
    return dict(corrected=crossing(rows, "corrected"), flipped=crossing(rows, "flipped"),
                observed=midpoint(x for x, _ in observed), oracle=lower_median(c for _, c in pairs),
                observed_lower=lower_median(x for x, _ in observed))


def exact_curve(pairs):
    observed = observe(pairs)
    for row in steps(Counter(observed)):
        truth = F(sum(c > row.time for _, c in pairs), len(pairs))
        yield dict(time=row.time, event_risk=row.risk, censor_risk=row.censor_risk,
                   G=row.corrected, G_flip=row.flipped, G_truth=truth,
                   difference=row.corrected-truth, observed_tail=row.observed_tail)


def write_rows(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def add_study(subs):
    parser = subs.add_parser("study", help="sample finite joint laws and save exact population and raw results")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--event", choices=EVENT, nargs="+", default=list(EVENT))
    parser.add_argument("--censor", choices=CENSOR, nargs="+", default=list(CENSOR))
    parser.add_argument("--width", type=int, nargs="+", default=[1, 3])
    parser.add_argument("--mode", choices=MODES, nargs="+", default=list(MODES))
    parser.add_argument("--n", type=int, default=60)
    parser.add_argument("--reps", type=int, default=250)
    parser.add_argument("--seed", type=int, default=8940)


def run_study(args):
    if args.n < 1 or args.reps < 1 or min(args.width) < 1:
        raise ValueError("n, reps and clock width must be positive")
    for axis in (args.event, args.censor, args.width, args.mode):
        if len(set(axis)) != len(axis):
            raise ValueError("duplicate scenario parameter")
    filenames = ("population.csv", "replicates.csv", "summary.csv")
    args.out.mkdir(parents=True, exist_ok=True)
    if any((args.out / name).exists() for name in filenames):
        raise ValueError("output files exist; choose a fresh output directory")
    exact, raw, summary = [], [], []
    for values in product(args.event, args.censor, args.width, args.mode):
        config = dict(zip(PARAMS, values))
        pairs = population(*values)
        target = lower_median([c for _, c in pairs])
        for row in exact_curve(pairs):
            exact.append(config | row)
        trials = []
        for replicate in range(args.reps):
            seed = args.seed + replicate
            rng = random.Random(seed)
            sample = [pairs[rng.randrange(len(pairs))] for _ in range(args.n)]
            trial = estimates(sample)
            trials.append(trial)
            raw.append(config | dict(seed=seed, n=args.n, target=target) | trial
                       | {"observed": midpoint_token(trial["observed"])})
        for method in trials[0]:
            errors = [r[method] - target for r in trials if r[method] is not None]
            missing = 1 - F(len(errors), args.reps)
            summary.append(config | dict(n=args.n, reps=args.reps, target=target, method=method,
                reached=len(errors), nr_rate=float(missing),
                nr_mcse=sqrt(float(missing*(1-missing)/args.reps)),
                bias_when_reached=float(mean(errors)) if errors else None,
                bias_mcse=stdev(errors)/sqrt(len(errors)) if len(errors)>1 else None))
    for filename, rows in zip(filenames, (exact, raw, summary)):
        write_rows(args.out / filename, rows)
    print(f"{len(summary)//len(trials[0])} scenarios, {len(raw)} cohort results in {args.out}")


