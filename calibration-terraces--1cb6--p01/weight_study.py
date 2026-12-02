"""Secondary weight ablations and feasible variance estimation for the fixed design."""
from collections import defaultdict
import csv
import json
from math import sqrt
from statistics import fmean

from calibration import GRID, KNOTS, SEEDS, SHAPES, bootstrap_gain, interpolate, observe, pava, transfer


def pooled_variances(samples, groups):
    """Estimate each known band's common variance from within-standard residuals."""
    totals = defaultdict(float)
    df = defaultdict(int)
    for values, group in zip(samples, groups, strict=True):
        center = fmean(values)
        totals[group] += sum((y - center)**2 for y in values)
        df[group] += len(values) - 1
    if any(d <= 0 or totals[g] <= 0 for g, d in df.items()):
        raise ValueError("each noise class needs positive residual variance")
    return [totals[g] / df[g] for g in groups]


def trial(seed, training):
    records = observe(seed, training)
    samples = [ys for ys, sigma in records]
    variances = [sigma**2 for ys, sigma in records]
    means = [fmean(ys) for ys in samples]
    sizes = [len(ys) for ys in samples]
    groups = [i // 4 % 2 for i in range(len(records))]
    estimates = pooled_variances(samples, groups)
    # A per-knot estimate illustrates what happens with only 2–8 replicates.
    local = pooled_variances(samples, range(len(samples)))
    weights = {
        "equal": [1] * len(samples),
        "count_only": sizes,
        "variance_only": [1 / v for v in variances],
        "joint_known": [n / v for n, v in zip(sizes, variances)],
        "inverse_mistake": [n * v for n, v in zip(sizes, variances)],
        "joint_band_estimate": [n / v for n, v in zip(sizes, estimates)],
        "joint_knot_estimate": [n / v for n, v in zip(sizes, local)],
    }
    for name, weight in weights.items():
        fitted = interpolate(KNOTS, pava(means, weight), GRID)
        for scene in (("A", "shift") if training == "A" else ("B",)):
            loss = fmean((y - transfer(x, SHAPES[scene]))**2 for x, y in zip(GRID, fitted))
            yield {"scenario": scene, "seed": seed, "weight_rule": name, "rmse": sqrt(loss)}


def run(output, primary_rows):
    rows = [row for seed in range(SEEDS) for training in ("A", "B") for row in trial(seed, training)]
    with (output / "weight_scores.csv").open("w", newline="", encoding="utf8") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    summary = {}
    for scene in SHAPES:
        by_method = defaultdict(list)
        for row in rows:
            if row["scenario"] == scene:
                by_method[row["weight_rule"]].append(row["rmse"])
        raw_rmse = {r["seed"]: r["rmse"] for r in primary_rows
                    if r["scenario"] == scene and r["model"] == "raw"}
        worse = sum(r["rmse"] > raw_rmse[r["seed"]] for r in rows
                    if r["scenario"] == scene and r["weight_rule"] == "joint_known")
        summary[scene] = {
            "joint_known_worse_than_raw_seeds": worse,
            "mean_rmse": {method: fmean(values) for method, values in by_method.items()},
            "band_estimate_gain_vs_equal": bootstrap_gain(by_method["equal"], by_method["joint_band_estimate"]),
            "band_estimate_gain_vs_known": bootstrap_gain(by_method["joint_known"], by_method["joint_band_estimate"]),
        }
    (output / "weight_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    return summary
