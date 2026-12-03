"""Reproducible chronological scoreline forecasts on a known synthetic generator."""
import argparse
import csv
import gzip
import io
import json
import math
import os
import random
import statistics
import sys
import tempfile
from collections import Counter
from pathlib import Path

from model import CELLS, FIXTURES, expected_gain_line, feasible_interval, fit, sampler

REGIMES = {"stable": (-.16, -.16), "null": (0., 0.), "reversal": (-.16, .16)}
SIZES = (80, 320, 960, 2400)
TRAIN, TEST, REPLICATES = 2400, 1200, 40
T975_DF39 = 2.0226909200367604


def stream(regime, rep, phase):
    """Replay each phase independently; retain absolute chronological indices."""
    idx = list(REGIMES).index(regime)
    is_test = int(phase == "test")
    seed = 487703 + 1000*idx + 2*rep + is_test
    rng = random.Random(seed)
    rho = REGIMES[regime][is_test]
    draws = [sampler(f, rho) for f in FIXTURES]
    start, stop = (TRAIN, TRAIN+TEST) if is_test else (0, TRAIN)
    for t in range(start, stop):
        i = t % len(FIXTURES)
        home, away = draws[i](rng)
        yield t, i, home, away


def mean_ci(values):
    avg = statistics.mean(values)
    half = T975_DF39*statistics.stdev(values)/math.sqrt(REPLICATES)
    return {"mean": avg, "lo95": avg-half, "hi95": avg+half}


def trial(regime, rep):
    prefixes = {}
    low_counts = [[0]*4 for _ in FIXTURES]
    for t, i, h, a in stream(regime, rep, "train"):
        if h < 2 and a < 2:
            low_counts[i][2*h+a] += 1
        if t+1 == TRAIN or (regime == "stable" and t+1 in SIZES):
            prefixes[t+1] = fit(low_counts)
    fitted = prefixes[TRAIN]
    test_counts = [Counter() for _ in FIXTURES]
    for _, i, h, a in stream(regime, rep, "test"):
        test_counts[i][h, a] += 1

    nll_base = gain = brier_base = brier_fit = 0.
    for counts, fixture in zip(test_counts, FIXTURES):
        draw0 = fixture.draw
        draw1 = fixture.draw_probability(fitted)
        for (h, a), n in counts.items():
            base_logp = (h*math.log(fixture.home)-fixture.home-math.lgamma(h+1)
                         + a*math.log(fixture.away)-fixture.away-math.lgamma(a+1))
            nll_base -= n*base_logp
            if h <= 1 and a <= 1:
                gain += n*math.log1p(fixture.coefficients[2*h+a]*fitted)
            brier_base += n*(draw0-(h == a))**2
            brier_fit += n*(draw1-(h == a))**2
    intercept, slope = expected_gain_line(fitted)
    true = REGIMES[regime][1]
    row = dict(regime=regime, replicate=rep, fitted_rho=fitted,
               baseline_nll=nll_base/TEST, fitted_nll=(nll_base-gain)/TEST,
               gain=gain/TEST, expected_gain=intercept+slope*true,
               baseline_draw_brier=brier_base/TEST, fitted_draw_brier=brier_fit/TEST,
               draw_brier_gain=(brier_base-brier_fit)/TEST)
    return row, prefixes, low_counts, test_counts


def sensitivity(prefixes):
    points = []
    lower, upper = feasible_interval()
    for size in SIZES:
        rhos = [p[size] for p in prefixes]
        lines = [expected_gain_line(r) for r in rhos]
        intercept, slope = map(statistics.mean, zip(*lines))
        root = -intercept/slope if slope else None
        points.append(dict(train=size, mean_fitted_rho=statistics.mean(rhos),
                           interior_break_even=root if root is not None and lower < root < upper else None,
                           intercept=intercept, slope=slope, gain_at_minus_016=intercept-.16*slope,
                           boundary_fits=sum(min(abs(r-lower), abs(r-upper)) < 1e-7 for r in rhos)))
    return points


def run():
    raw, prefixes, counts = [], [], []
    for name in REGIMES:
        for rep in range(REPLICATES):
            row, fitted, train_low, test = trial(name, rep)
            raw.append(row)
            if name == "stable":
                prefixes.append(fitted)
            for i, fixture_counts in enumerate(train_low):
                for (h, a), n in zip(CELLS, fixture_counts):
                    counts.append((name, rep, "train_low", i, h, a, n))
            for i, fixture_counts in enumerate(test):
                for (h, a), n in sorted(fixture_counts.items()):
                    counts.append((name, rep, "test", i, h, a, n))
    summary = {}
    for name in REGIMES:
        group = [r for r in raw if r["regime"] == name]
        summary[name] = {key: mean_ci([r[key] for r in group]) for key in group[0]
                         if key not in ("regime", "replicate")}
    gates = dict(stable_gain=summary["stable"]["gain"]["lo95"] > 0,
                 rho_recovery=abs(summary["stable"]["fitted_rho"]["mean"]+.16) <= .04,
                 null_expectation=max(r["expected_gain"] for r in raw if r["regime"] == "null") <= 1e-12,
                 reversal_loss=summary["reversal"]["gain"]["hi95"] < 0)
    invariants = []
    for fixture in FIXTURES:
        for rho in (-.16, 0., .16):
            delta = [q-p for q,p in zip(fixture.low_probabilities(rho), fixture.base)]
            invariants.extend(map(abs, (sum(delta), delta[0]+delta[1], delta[2]+delta[3],
                                        delta[0]+delta[2], delta[1]+delta[3])))
    gates["mass_and_marginals"] = max(invariants) < 1e-12
    report = dict(replicates_per_regime=REPLICATES, train=TRAIN, test=TEST, regimes=summary,
                  sensitivity=sensitivity(prefixes), gates=gates, null_max_expected_gain=max(
                      r["expected_gain"] for r in raw if r["regime"] == "null"),
                  max_mass_marginal_error=max(invariants))
    return report, raw, prefixes, counts


def fitted_prefixes(size, insets):
    by_inset = {eps: [] for eps in insets}
    for rep in range(REPLICATES):
        counts = [[0]*4 for _ in FIXTURES]
        for t, i, home, away in stream("stable", rep, "train"):
            if home < 2 and away < 2:
                counts[i][2*home + away] += 1
            if t+1 == size:
                break
        for eps in by_inset:
            by_inset[eps].append(fit(counts, eps))
    return by_inset


def display(report):
    print("Exact-score gains (nats/match); positive favors Dixon-Coles.")
    print("regime     baseline NLL    fitted NLL      gain      paired 95% CI        exact E[gain]")
    for name, data in report["regimes"].items():
        g = data["gain"]
        print(f"{name:10} {data['baseline_nll']['mean']:11.6f} {data['fitted_nll']['mean']:13.6f}"
              f" {g['mean']:+.6f} [{g['lo95']:+.6f}, {g['hi95']:+.6f}]"
              f" {data['expected_gain']['mean']:+.6f}")
    print("\nStable history: expected gain when future dependence weakens")
    print("train      break-even rho      gain at -0.16     constrained fits / 40")
    for point in report["sensitivity"]:
        root = point["interior_break_even"]
        label = "outside domain" if root is None else f"{root:+.6f}"
        print(f"{point['train']:5} {label:>19} {point['gain_at_minus_016']:+18.6f} {point['boundary_fits']:18}")
    print("\nRegistered gates: "+", ".join(f"{k}={'pass' if v else 'fail'}" for k,v in report["gates"].items()))


def export(target, report, rows, prefixes, counts):
    if target.exists():
        raise ValueError(f"output path already exists: {target}. Choose a new directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temporary:
        dest = Path(temporary)/"result"
        dest.mkdir()
        (dest/"summary.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        with (dest/"replicates.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        with (dest/"prefixes.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(("stable_replicate", "train", "fitted_rho"))
            writer.writerows((i, size, fitted[size]) for i, fitted in enumerate(prefixes) for size in SIZES)
        with (dest/"counts.csv.gz").open("wb") as handle, gzip.GzipFile(filename="", fileobj=handle, mode="wb", mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as txt:
                writer = csv.writer(txt)
                writer.writerow(("regime", "replicate", "phase", "fixture", "home_goals", "away_goals", "matches"))
                writer.writerows(counts)
        os.rename(dest, target)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    analysis = commands.add_parser("run", help="run the complete registered study")
    analysis.add_argument("--out", type=Path, help="save tables into a new directory")
    replay = commands.add_parser("replay", help="rebuild a chronological score stream")
    replay.add_argument("regime", choices=REGIMES)
    replay.add_argument("replicate", type=int)
    replay.add_argument("phase", choices=("train", "test"))
    replay.add_argument("--count", type=int, help="number of rows (default: entire phase)")
    boundaries = commands.add_parser("boundary", help="refit four nested histories at three boundary insets")
    transfer = commands.add_parser("transfer", help="evaluate fixed future dependencies across 40 training histories")
    transfer.add_argument("--train", type=int, choices=SIZES, default=TRAIN)
    transfer.add_argument("future", nargs="+", type=float, help="one or more true future rho values")
    args = p.parse_args(argv)
    if args.command == "transfer":
        lower, upper = feasible_interval()
        if any(not lower <= rho <= upper for rho in args.future):
            p.error(f"future rho must be finite and between {lower} and {upper}")
        fits = fitted_prefixes(args.train, (1e-10,))[1e-10]
        lines = [expected_gain_line(fitted) for fitted in fits]
        writer = csv.writer(sys.stdout)
        writer.writerow(("train", "future_rho", "mean_expected_gain", "mc_lo95", "mc_hi95",
                         "training_histories_with_positive_expected_gain", "histories"))
        for rho in args.future:
            gains = [a + rho*b for a, b in lines]
            ci = mean_ci(gains)
            writer.writerow((args.train, rho, ci["mean"], ci["lo95"], ci["hi95"],
                             sum(x > 0 for x in gains), len(gains)))
        return
    if args.command == "boundary":
        writer = csv.writer(sys.stdout)
        writer.writerow(("train", "inset", "mean_expected_gain_at_minus_016", "fitted_boundary_count"))
        lo, hi = feasible_interval()
        for size in SIZES:
            for eps, fits in fitted_prefixes(size, (1e-14, 1e-10, 1e-6)).items():
                lines = [expected_gain_line(rho) for rho in fits]
                gain = statistics.mean(a - 0.16*b for a, b in lines)
                n = sum(rho in (lo+eps, hi-eps) for rho in fits)
                writer.writerow((size, eps, gain, n))
        return
    if args.command == "replay":
        if not 0 <= args.replicate < REPLICATES:
            p.error("replicate must be 0 through 39")
        length = TRAIN if args.phase == "train" else TEST
        n = length if args.count is None else args.count
        if not 1 <= n <= length:
            p.error(f"count must be between 1 and {length}")
        writer = csv.writer(sys.stdout)
        writer.writerow(("index", "fixture", "home_mean", "away_mean", "home_goals", "away_goals"))
        for i, (t, idx, h, a) in enumerate(stream(args.regime, args.replicate, args.phase)):
            if i == n:
                break
            fixture = FIXTURES[idx]
            writer.writerow((t, idx, fixture.home, fixture.away, h, a))
        return
    if args.out and args.out.exists():
        p.error("output path exists; choose a new directory")
    report, rows, prefixes, counts = run()
    if args.out:
        try:
            export(args.out, report, rows, prefixes, counts)
        except (ValueError, OSError) as exc:
            p.error(str(exc))
    display(report)
    if not all(report["gates"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
