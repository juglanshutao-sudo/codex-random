"""Paired forward-calibration experiment. Distances and responses are normalized."""
from bisect import bisect_right
from collections import defaultdict
from math import isfinite, sqrt
from random import Random
from statistics import fmean

KNOTS = tuple(i / 31 for i in range(32))
GRID = tuple((i + (j + .5) / 20) / 31 for i in range(31) for j in range(20))
SHAPES = {"A": (.30, .65), "B": (.15, .45), "shift": (.43, .78)}
MODELS = ("raw", "equal", "precision")
SEEDS = 80
BOOTSTRAPS = 2000


def transfer(x, bounds):
    a, b = bounds
    return (min(x, a) + max(x - b, 0.0)) / (1 - b + a)


def observe(seed, shape):
    noise = Random(seed)
    records = []
    for index, x in enumerate(KNOTS):
        count = (2, 4, 8)[index % 3]
        sigma = (.035, .14)[index // 4 % 2]
        readings = [transfer(x, SHAPES[shape]) + noise.gauss(0, sigma) for _ in range(count)]
        records.append((readings, sigma))
    return records


def pava(values, weights):
    """Return weighted least-squares nondecreasing values in input order."""
    if len(values) != len(weights) or not values:
        raise ValueError("expected equally long, nonempty values and weights")
    blocks = []
    for value, weight in zip(values, weights):
        if not isfinite(value) or not isfinite(weight) or weight <= 0:
            raise ValueError("PAVA needs finite observations and positive finite weights")
        blocks.append((value * weight, weight, 1))
        while len(blocks) > 1:
            left, right = blocks[-2:]
            if left[0] / left[1] <= right[0] / right[1]:
                break
            blocks[-2:] = [tuple(a + b for a, b in zip(left, right))]
    return [total / weight for total, weight, size in blocks for _ in range(size)]


def interpolate(xs, ys, grid):
    """Interpolate in-range coordinates; extrapolation is outside this experiment."""
    if len(xs) != len(ys) or len(xs) < 2 or any(a >= b for a, b in zip(xs, xs[1:])):
        raise ValueError("expected aligned, strictly increasing calibration coordinates")
    predicted = []
    for x in grid:
        if not xs[0] <= x <= xs[-1]:
            raise ValueError("requested value lies outside calibrated range")
        i = min(bisect_right(xs, x) - 1, len(xs) - 2)
        fraction = (x - xs[i]) / (xs[i + 1] - xs[i])
        predicted.append(ys[i] + fraction * (ys[i + 1] - ys[i]))
    return predicted


def fit(records):
    means = [fmean(values) for values, _ in records]
    weights = [len(values) / sigma**2 for values, sigma in records]
    return {"raw": means, "equal": pava(means, [1] * len(means)), "precision": pava(means, weights)}


def score(grid, predicted, bounds):
    a, b = bounds
    losses = [(est - transfer(x, bounds))**2 for x, est in zip(grid, predicted)]
    return {
        "rmse": sqrt(fmean(losses)),
        "flat_rmse": sqrt(fmean(loss for x, loss in zip(grid, losses) if a <= x <= b)),
        "slope_rmse": sqrt(fmean(loss for x, loss in zip(grid, losses) if x < a or x > b)),
        "descending_steps": sum(left - right > 1e-12 for left, right in zip(predicted, predicted[1:])),
    }


def bootstrap_gain(base, candidate):
    """Ratio of seed means. Reuse paired seed indices across both methods."""
    def gain(xs, ys):
        return 1 - sum(ys) / sum(xs)

    n = len(base)
    rng = Random(53525)
    estimates = []
    for _ in range(BOOTSTRAPS):
        indices = rng.choices(range(n), k=n)
        estimates.append(gain([base[i] for i in indices], [candidate[i] for i in indices]))
    estimates.sort()

    def percentile(q):
        index = q * (BOOTSTRAPS - 1)
        lo = int(index)
        return estimates[lo] + (index - lo) * (estimates[lo + 1] - estimates[lo])

    return {"gain": gain(base, candidate), "lo": percentile(.025), "hi": percentile(.975)}


def experiment():
    rows, observations = [], []
    for seed in range(SEEDS):
        for training in ("A", "B"):
            records = observe(seed, training)
            for idx, (values, sigma) in enumerate(records):
                for replicate, value in enumerate(values):
                    observations.append((training, seed, idx, replicate, sigma, value))
            for model, knots in fit(records).items():
                predicted = interpolate(KNOTS, knots, GRID)
                for scenario in (("A", "shift") if training == "A" else ("B",)):
                    rows.append({"scenario": scenario, "seed": seed, "model": model,
                                 **score(GRID, predicted, SHAPES[scenario])})
    return rows, observations


def summarize(rows):
    grouped = defaultdict(list)
    for row in sorted(rows, key=lambda item: item["seed"]):
        grouped[row["scenario"], row["model"]].append(row)
    scenarios = {}
    for scenario in SHAPES:
        methods = {}
        for model in MODELS:
            sample = grouped[scenario, model]
            methods[model] = {k: fmean(item[k] for item in sample)
                              for k in ("rmse", "flat_rmse", "slope_rmse")}
            methods[model]["descending_curves"] = sum(item["descending_steps"] > 0 for item in sample)
        def losses(model):
            return [item["rmse"] for item in grouped[scenario, model]]
        scenarios[scenario] = {
            "methods": methods,
            "precision_vs_raw": bootstrap_gain(losses("raw"), losses("precision")),
            "precision_vs_equal": bootstrap_gain(losses("equal"), losses("precision")),
        }
    accepted = all(scenarios[s]["precision_vs_raw"]["gain"] >= .15
                   and scenarios[s]["methods"]["precision"]["descending_curves"] == 0
                   for s in ("A", "B"))
    return {"seeds": SEEDS, "held_out_positions": len(GRID), "bootstrap_draws": BOOTSTRAPS,
            "accepted": accepted, "scenarios": scenarios}
