"""Compare observed bias and mean feasible width to exponential order statistics."""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean

from clock_model import estimate, exchange, delays
from experiment import BUDGETS, REGIMES, simulate, write_csv


def rounded_moments(scale):
    """Mean and variance of an exponential variable rounded to nearest integer."""
    q = math.exp(-1 / scale)
    one_minus_q = -math.expm1(-1 / scale)
    expected = math.exp(-0.5 / scale) / one_minus_q
    second_moment = expected * (1 + q) / one_minus_q
    return expected, second_moment - expected**2


def prediction(regime, independent_pairs):
    f, r, mf, mr = REGIMES[regime]
    a, b = mf / independent_pairs, mr / independent_pairs
    ea, va = rounded_moments(a)
    eb, vb = rounded_moments(b)
    return dict(continuous_bias_us=(f-r+a-b)/2, continuous_width_us=f+r+a+b,
                rounded_bias_us=(f-r+ea-eb)/2, rounded_width_us=f+r+ea+eb,
                bias_sd_us=math.sqrt(va+vb)/2, width_sd_us=math.sqrt(va+vb))


def clustered(seed):
    """Replay four queue pairs in eight-probe blocks, with fresh timestamps."""
    truth, stamps = simulate("Q", seed)
    replay = []
    for i in range(32):
        forward, reverse = delays(stamps[i//8], truth)
        replay.append(exchange(i*1000000, truth, forward, reverse, 137))
    point = estimate(replay)
    return dict(seed=seed, probes=32, independent_pairs=4, truth=truth,
                intersection=float(point.intersection), width=point.upper-point.lower)


def compare(label, regime, n, independent_pairs, rows):
    theory = prediction(regime, independent_pairs)
    bias = mean(float(row["intersection"])-int(row["truth"]) for row in rows)
    width = mean(int(row["width"]) for row in rows)
    bias_se = theory["bias_sd_us"]/math.sqrt(len(rows))
    width_se = theory["width_sd_us"]/math.sqrt(len(rows))
    return dict(model=label, regime=regime, probes=n, independent_pairs=independent_pairs,
                trials=len(rows), observed_bias_us=bias, observed_mean_width_us=width,
                **theory, bias_mean_se_us=bias_se, width_mean_se_us=width_se,
                bias_residual_se=(bias-theory["rounded_bias_us"])/bias_se,
                width_residual_se=(width-theory["rounded_width_us"])/width_se)


def run(raw_path, out):
    cells = defaultdict(list)
    with raw_path.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            cells[row["regime"], int(row["probes"])].append(row)
    expected = {(regime,n) for regime in REGIMES for n in BUDGETS}
    if set(cells) != expected:
        raise ValueError("expected the 12 preregistered regime/budget cells")
    summary = []
    for regime in REGIMES:
        for n in BUDGETS:
            rows = cells[regime,n]
            if sorted(int(row["seed"]) for row in rows) != list(range(1000,1256)):
                raise ValueError(f"{regime}/{n}: expected unique trial seeds 1000 to 1255")
            summary.append(compare("independent",regime,n,n,rows))
    blocked = [clustered(seed) for seed in range(1000,1256)]
    summary.append(compare("eight-probe blocks","Q",32,4,blocked))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out/"theory.csv", summary)
    write_csv(out/"clustered.csv", blocked)
    print(f"Saved {len(summary)} comparisons and {len(blocked)} clustered trials in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        run(args.trials, args.out)
    except (OSError, ValueError, KeyError, csv.Error) as err:
        parser.exit(2, f"clock-corridor benchmark: {err}\n")
