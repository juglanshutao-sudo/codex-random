"""Reconstruct summaries from serialized raw evidence and audit the reference."""
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def rows(root, name):
    path = root / name
    opener = gzip.open if name.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def check(root):
    cfg = json.loads((root / "run.json").read_text())["config"]
    raw = defaultdict(list)
    for row in rows(root, "fixture_runs.csv.gz"):
        assert int(row["count"]) == int(row["n"])
        key = row["n"], row["order"], row["method"]
        assert int(row["replicate"]) == len(raw[key])
        raw[key].append(float(row["estimate_C"]) - 22.)
    for row in rows(root, "fixture.csv"):
        errors = np.asarray(raw.pop((row["n"], row["order"], row["method"])))
        assert len(errors) == cfg["fixture_repeats"]
        np.testing.assert_allclose([errors.mean(), np.mean(errors**2)], [float(row["bias_C"]), float(row["mse_C2"])])
        assert row["calibration_pass"] == "1"
    assert not raw

    observations = {(r["regime"], int(r["path"]), int(r["step"])): r for r in rows(root, "inputs.csv.gz")}
    steps = cfg["steps"]
    assert len(observations) == len(cfg["regimes"]) * cfg["paths"] * steps
    for regime in cfg["regimes"]:
        # Condition the joint Gaussian directly on all preceding observations of one path.
        # This reference uses dense covariance solves and does not call kalman_step.
        times = np.arange(1, steps+1)
        phi = cfg["phi"]
        variances = cfg["prior_sd"]**2 * phi**(2*times) + regime["q"]**2 * (1-phi**(2*times))/(1-phi**2)
        covariance = variances[np.minimum.outer(times,times)-1] * phi**np.abs(np.subtract.outer(times,times))
        valid, y = [], []
        for t in range(steps):
            row = observations[regime["name"], 0, t+1]
            gap = regime["gap"]
            missing = bool(gap and gap[0] <= t+1 <= gap[1])
            assert (row["observation_C"] == "") == missing
            if not missing:
                valid.append(t)
                y.append(float(row["observation_C"])-cfg["mean"])
            observed_cov = covariance[np.ix_(valid, valid)] + regime["r"]**2 * np.eye(len(valid))
            cross = covariance[t, valid]
            coefficient = np.linalg.solve(observed_cov, cross)
            np.testing.assert_allclose([cfg["mean"] + coefficient @ y, variances[t] - coefficient @ cross],
                                       [float(row["kalman_C"]), float(row["posterior_variance_C2"])], atol=1e-11)

    grouped = defaultdict(list)
    for row in rows(root, "estimates.csv.gz"):
        p, t = int(row["path"]), int(row["step"])
        ref = observations[row["regime"], p, t]
        estimate = float(row["estimate_C"])
        key = row["regime"], row["n"], row["order"], row["method"], p
        assert len(grouped[key]) == t-1
        grouped[key].append([(estimate - float(ref["kalman_C"]))**2, (estimate - float(ref["truth_C"]))**2])
    summaries = defaultdict(list)
    for row in rows(root, "paths.csv"):
        cell = row["regime"], row["n"], row["order"], row["method"]
        p = int(row["path"])
        sample = grouped.pop((*cell, p))
        assert len(sample) == steps and p == len(summaries[cell])
        mean = np.mean(sample, axis=0)
        np.testing.assert_allclose(mean, [float(row["oracle_mse_C2"]), float(row["truth_mse_C2"])])
        summaries[cell].append(mean)
    assert not grouped
    cells = len(cfg["regimes"]) * len(cfg["particle_counts"]) * 6
    assert len(summaries) == cells
    tracking = list(rows(root, "tracking.csv"))
    assert len(tracking) == cells
    for row in tracking:
        cell = row["regime"], row["n"], row["order"], row["method"]
        path_losses = summaries[cell]
        assert len(path_losses) == cfg["paths"]
        np.testing.assert_allclose(np.sqrt(np.mean(path_losses, axis=0)),
                                   [float(row["oracle_rmse_C"]), float(row["truth_rmse_C"])])
    contrasts = list(rows(root, "contrasts.csv"))
    assert len(contrasts) == cells // 6 * 7
    assert sum(int(row["preregistered"]) for row in contrasts) == 1
    regime_names = [r["name"] for r in cfg["regimes"]]
    for row in contrasts:
        a = row["regime"], row["n"]
        left = np.array(summaries[(*a, row["order"], row["method"])])[:, 0]
        right = np.array(summaries[(*a, row["baseline_order"], row["baseline_method"])])[:, 0]
        rid = regime_names.index(a[0])
        generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence([cfg["seed"],401,rid,int(a[1])])))
        samples = generator.integers(cfg["paths"], size=(cfg["bootstrap_repeats"], cfg["paths"]))
        # Pair before averaging; subtract separate means here as an independent calculation.
        distribution = left[samples].mean(axis=1) - right[samples].mean(axis=1)
        np.testing.assert_allclose([left.mean()-right.mean(), *np.quantile(distribution, [0.025,0.975])],
                                   [float(row[k]) for k in ("delta_mse_C2","low95_C2","high95_C2")], atol=1e-14)


if __name__ == "__main__":
    check(Path(__file__).resolve().parent / "evidence")
    print("Verified raw fixtures, direct Gaussian oracle, sequential estimates, paired contrasts and confidence intervals.")
