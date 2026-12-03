"""Compare a balanced ranked-set survey with two simple random surveys."""
import argparse
import csv
import gzip
import io
import json
import math
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

import numpy as np
from budget import cost_boundary, uniform_mse_ratio
from finite_frame import FiniteFrame, read_paired


def money(value, field, positive=False):
    try:
        decimal = Decimal(str(value))
        if not decimal.is_finite() or decimal < 0 or (positive and decimal == 0):
            raise ValueError
        return Fraction(decimal)
    except (ValueError, InvalidOperation):
        raise ValueError(f"{field} must be a finite {'positive' if positive else 'nonnegative'} amount") from None


def integer(config, field, low, high):
    n = config[field]
    if type(n) is not int or not low <= n <= high:
        raise ValueError(f"{field} must be an integer in [{low}, {high}]")
    return n


def plan(config):
    k = integer(config, "k", 1, 32)
    budget = money(config["budget"], "budget", True)
    assay = money(config["assay_cost"], "assay_cost", True)
    screen = money(config["screen_cost"], "screen_cost")
    candidates = k * k if k > 1 else 0
    cycle_cost = k * assay + candidates * screen
    cycles = budget // cycle_cost
    if cycles == 0:
        raise ValueError(f"budget cannot buy one balanced cycle (cost {float(cycle_cost):g})")
    srs_n = budget // assay
    if max(cycles * k * k, srs_n) > 1_000_000:
        raise ValueError("design exceeds 1,000,000 draws per repetition")
    return dict(cycles=cycles, rss_measured=k * cycles, rss_screened=candidates * cycles,
                rss_spend=float(cycles * cycle_cost), srs_equal_measured=k * cycles,
                srs_equal_spend=float(k * cycles * assay), srs_budget_measured=srs_n,
                srs_budget_spend=float(srs_n * assay), srs_screened=0)


def population(spec, base_dir="."):
    kind = spec["kind"]
    if kind == "uniform":
        return Fraction(0), 0.5, 1 / 12, lambda rng, size: rng.random(size), None
    if kind == "exponential":
        return Fraction(0), 1., 1., lambda rng, size: rng.exponential(size=size), None
    if kind == "discrete":
        frame = FiniteFrame(spec["values"])
        draw = lambda rng, size: rng.choice(frame.values, size=size)
    elif kind == "paired_csv":
        frame = read_paired(spec, base_dir)
        draw = lambda rng, size: rng.integers(frame.size, size=size)
    else:
        raise ValueError("population.kind must be uniform, exponential, discrete or paired_csv")
    return frame.origin, float(frame.mean), float(frame.variance), draw, frame


def select_paired(ids, frame, p, rng):
    # Sorting only proxy levels lets the selected row determine the measured target.
    sorted_positions = np.argsort(frame.levels[ids], axis=-1, kind="stable")
    positions = np.diagonal(sorted_positions, axis1=-2, axis2=-1)
    if p and ids.shape[-1] > 1:
        random_positions = rng.integers(ids.shape[-1], size=positions.shape)
        positions = np.where(rng.random(positions.shape) < p, random_positions, positions)
    selected_ids = np.take_along_axis(ids, positions[..., None], axis=-1)[..., 0]
    return frame.values[selected_ids]


def select(groups, p, rng):
    # One private group per (repetition, cycle, target rank).
    k = groups.shape[-1]
    sorted_values = np.sort(groups, axis=-1)
    perfect = np.diagonal(sorted_values, axis1=-2, axis2=-1)
    if p == 0 or k == 1:
        return perfect
    random_indices = rng.integers(k, size=perfect.shape)
    random_selection = np.take_along_axis(groups, random_indices[..., None], axis=-1)[..., 0]
    # For one designated rank a uniform permutation is equivalent to one uniform index.
    return np.where(rng.random(perfect.shape) < p, random_selection, perfect)


def ratio_interval(numerator, denominator):
    a, b = float(numerator.mean()), float(denominator.mean())
    if a <= 0 or b <= 0:
        return {"estimate": None, "ci95": None, "log_se": None}
    influence = numerator / a - denominator / b
    se = float(influence.std(ddof=1)) / math.sqrt(len(numerator))
    ratio = a / b
    return dict(estimate=ratio, ci95=[ratio * math.exp(-1.96 * se), ratio * math.exp(1.96 * se)], log_se=se)


def simulate(config, base_dir="."):
    counts = plan(config)
    k = config["k"]
    p = config["shuffle_probability"]
    if type(p) not in (int, float) or not 0 <= p <= 1:
        raise ValueError("shuffle_probability must be in [0,1]")
    repeats = integer(config, "repeats", 2, 1_000_000)
    seed = integer(config, "seed", 0, 2**63 - 1)
    origin, mu, variance, draw, frame = population(config["population"], base_dir)
    paired = frame is not None and frame.proxy
    streams = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(3)]
    values = np.empty((repeats, 3))
    cycle_count = counts["cycles"]
    batch = max(1, min(256, 200_000 // max(cycle_count * k * k, counts["srs_budget_measured"])))
    for start in range(0, repeats, batch):
        end = min(start + batch, repeats)
        groups = draw(streams[0], (end-start, cycle_count, k, k))
        ranks = select_paired(groups, frame, p, streams[1]) if paired else select(groups, p, streams[1])
        srs = draw(streams[2], (end-start, counts["srs_budget_measured"]))
        if paired:
            srs = frame.values[srs]
        values[start:end, 0] = ranks.mean(axis=(1, 2))
        values[start:end, 1] = srs[:, :counts["rss_measured"]].mean(axis=1)
        values[start:end, 2] = srs.mean(axis=1)
    errors = values - mu
    losses = errors ** 2
    equal = ratio_interval(losses[:, 0], losses[:, 1])
    same_budget = ratio_interval(losses[:, 0], losses[:, 2])
    # Continuous allocation approximation; complete rounds are used in all simulations.
    crossover = None
    if k > 1 and equal["estimate"] is not None:
        crossover = float(config["assay_cost"]) * (1 / equal["estimate"] - 1) / k
    methods = {}
    for i, name in enumerate(("rss", "srs_equal", "srs_budget")):
        methods[name] = dict(bias=float(errors[:, i].mean()), bias_mcse=float(errors[:, i].std(ddof=1)/math.sqrt(repeats)),
                             mse=float(losses[:, i].mean()))
    diagnostics = None
    if frame is not None:
        theoretical, diagnostics = frame.analyze(k, p)
    elif config["population"]["kind"] == "exponential":
        # Independent exponential spacings have means 1/k, 1/(k-1), ..., 1.
        means = [sum(Fraction(1, k-i) for i in range(j)) for j in range(1, k+1)]
        between = sum((x-1)**2 for x in means) / k
        theoretical = 1 - (1-Fraction(str(p)))**2 * between
    else:
        theoretical = uniform_mse_ratio(k, p)
    boundary = cost_boundary(k, money(config["budget"],"budget"), money(config["assay_cost"],"assay_cost"), theoretical)
    report = dict(config=config, origin_fraction=str(origin), centered_truth_mean=mu,
                  truth_mean=float(origin)+mu, truth_variance=variance, counts=counts, methods=methods,
                  ratios=dict(equal_measure=equal, equal_budget=same_budget),
                  theoretical_equal_measure=None if theoretical is None else float(theoretical),
                  theoretical_equal_budget=None if theoretical is None else float(theoretical * counts["srs_budget_measured"]/counts["rss_measured"]),
                  finite_frame_diagnostics=diagnostics, integer_budget_boundary=boundary, continuous_screen_crossover_estimate=crossover)
    return report, values


def save(path, report, values):
    path.mkdir(parents=True, exist_ok=True)
    (path / "summary.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    with (path / "estimates.csv.gz").open("wb") as output:
        with gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(["rep", "rss", "srs_equal", "srs_budget", "rss_centered", "srs_equal_centered", "srs_budget_centered"])
                origin = float(Fraction(report["origin_fraction"]))
                writer.writerows((i, *(v + origin), *v) for i, v in enumerate(values, 1))


def load_config(path):
    text = path.read_text(encoding="utf-8")
    config = json.loads(text)
    # Preserve decimal literals wherever their exact ordering or price boundary matters.
    exact = json.loads(text, parse_float=str)
    for field in ("budget", "assay_cost", "screen_cost"):
        config[field] = exact[field]
    if config["population"]["kind"] == "discrete":
        config["population"]["values"] = exact["population"]["values"]
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="JSON study design")
    parser.add_argument("--out", type=Path, help="save summary.json and replication-level estimates.csv.gz")
    args = parser.parse_args()
    try:
        report, estimates = simulate(load_config(args.config), args.config.parent)
        if args.out:
            save(args.out, report, estimates)
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"rank-measure: {exc}\n")


if __name__ == "__main__":
    main()
