"""Replay the frozen Particle Order study and write raw and aggregate CSVs."""
import argparse
import csv
import gzip
import io
import json
import platform
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from resampling import METHODS, ancestor_indices

HERE = Path(__file__).resolve().parent


def rng(seed, *key):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, *key])))


@contextmanager
def table(out, filename, columns):
    """Use deterministic compression headers and a portable line terminator."""
    with (out / filename).open("wb") as target:
        binary = gzip.GzipFile(filename="", fileobj=target, mode="wb", mtime=0) if filename.endswith(".gz") else target
        with io.TextIOWrapper(binary, encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(columns.split())
            yield writer


def exact_fixture_mse(x, method):
    """Independently enumerate half-strata of the exact atomic distribution."""
    n = len(x)
    atoms = np.repeat(x, np.where(x == 19, 1, 3)).reshape(n, 2)
    if method == "multinomial":
        return atoms.var() / n
    if method == "stratified":
        return atoms.var(axis=1).sum() / n**2
    return atoms.mean(axis=0).var()


def fixtures(cfg, out):
    seed = cfg["seed"]
    with (table(out, "fixture_runs.csv.gz", "n order method replicate estimate_C count") as raw,
          table(out, "fixture.csv", "n order method repetitions bias_C mse_C2 mcse_C2 analytic_C2 calibration_pass") as summary):
        for n in cfg["fixture_sizes"]:
            original = np.tile([19., 23.], n // 2)
            orders = {
                "alternating": np.arange(n),
                "sorted": np.argsort(original, kind="stable"),
                "shuffled": rng(seed, 101, n).permutation(n)
            }
            repetitions = cfg["fixture_repeats"]
            for k, (order, indices) in enumerate(orders.items()):
                x = original[indices]
                weights = np.where(x == 19., 0.5, 1.5) / n
                for j, method in enumerate(METHODS):
                    uniforms = rng(seed, 102, n, k, j).random((repetitions, n))
                    ancestry = ancestor_indices(weights, uniforms, method)
                    means = x[ancestry].mean(axis=1)
                    errors = means - 22.
                    losses = errors**2
                    expected = exact_fixture_mse(x, method)
                    se = losses.std(ddof=1) / np.sqrt(repetitions)
                    passed = abs(losses.mean() - expected) <= max(1e-12, 5 * se)
                    raw.writerows((n, order, method, i, value, ancestry.shape[1]) for i, value in enumerate(means))
                    summary.writerow((n, order, method, repetitions, errors.mean(), losses.mean(), se, expected, int(passed)))
                    if not passed:
                        raise AssertionError(f"fixture analytic calibration failed: {n}/{order}/{method}")


def kalman_step(mean, var, obs, cfg, regime):
    center, phi = cfg["mean"], cfg["phi"]
    mean = center + phi * (mean - center)
    var = phi**2 * var + regime["q"]**2
    if obs is not None:
        gain = var / (var + regime["r"]**2)
        mean += gain * (obs - mean)
        var *= 1. - gain
    return mean, var


def simulate(cfg, regime_id, path):
    seed = cfg["seed"]
    regime = cfg["regimes"][regime_id]
    center = cfg["mean"]
    x = center + cfg["prior_sd"] * rng(seed, 201, regime_id, path, 0).normal()
    mean, var = center, cfg["prior_sd"]**2
    for t in range(1, cfg["steps"] + 1):
        shock = rng(seed, 201, regime_id, path, t).normal()
        noise = rng(seed, 202, regime_id, path, t).normal()
        x = center + cfg["phi"] * (x - center) + regime["q"] * shock
        gap = regime["gap"]
        obs = None if gap and gap[0] <= t <= gap[1] else x + regime["r"] * noise
        mean, var = kalman_step(mean, var, obs, cfg, regime)
        yield t, x, obs, mean, var


def particle_step(x, innovations, uniforms, obs, cfg, regime, method, order):
    center = cfg["mean"]
    x = center + cfg["phi"] * (x - center) + regime["q"] * innovations
    if obs is None:
        return x, x.mean()
    loglik = -0.5 * ((x - obs) / regime["r"])**2
    weights = np.exp(loglik - loglik.max())
    estimate = np.average(x, weights=weights)
    if order == "sorted":
        perm = np.argsort(x, kind="stable")
        x, weights = x[perm], weights[perm]
    return x[ancestor_indices(weights, uniforms, method)], estimate


def tracking(cfg, out):
    seed, paths, steps = cfg["seed"], cfg["paths"], cfg["steps"]
    cell_names = [(order, method) for order in ("native", "sorted") for method in METHODS]
    with (table(out, "inputs.csv.gz", "regime path step truth_C observation_C kalman_C posterior_variance_C2") as inputs,
          table(out, "estimates.csv.gz", "regime n path step order method estimate_C") as estimates,
          table(out, "paths.csv", "regime n path order method oracle_mse_C2 truth_mse_C2") as path_rows,
          table(out, "tracking.csv", "regime n order method oracle_rmse_C truth_rmse_C") as summaries,
          table(out, "contrasts.csv", "regime n order method baseline_order baseline_method delta_mse_C2 low95_C2 high95_C2 preregistered") as contrasts):
        for rid, regime in enumerate(cfg["regimes"]):
            name = regime["name"]
            simulated = [list(simulate(cfg, rid, p)) for p in range(paths)]
            for p, observations in enumerate(simulated):
                inputs.writerows((name, p, *row) for row in observations)
            for n in cfg["particle_counts"]:
                # Independent paths are the units of the paired percentile bootstrap.
                bootstrap = rng(seed, 401, rid, n).integers(paths, size=(cfg["bootstrap_repeats"], paths))
                losses = np.zeros((len(cell_names), paths, 2))
                for p, observations in enumerate(simulated):
                    initial = cfg["mean"] + cfg["prior_sd"] * rng(seed, 301, rid, p, n).normal(size=n)
                    particles = [initial.copy() for _ in cell_names]
                    for t, truth, obs, oracle, _ in observations:
                        shocks = rng(seed, 302, rid, p, n, t).normal(size=n)
                        uniforms = rng(seed, 303, rid, p, n, t).random(n)
                        for i, (order, method) in enumerate(cell_names):
                            particles[i], estimate = particle_step(particles[i], shocks, uniforms, obs, cfg, regime, method, order)
                            losses[i, p] += ((estimate - oracle)**2, (estimate - truth)**2)
                            estimates.writerow((name, n, p, t, order, method, estimate))
                losses /= steps
                for i, (order, method) in enumerate(cell_names):
                    for p, values in enumerate(losses[i]):
                        path_rows.writerow((name, n, p, order, method, *values))
                    summaries.writerow((name, n, order, method, *np.sqrt(losses[i].mean(axis=0))))
                    baselines = [0] if i else []
                    if order == "sorted" and method != "multinomial":
                        baselines.append(cell_names.index(("native", method)))
                    for base in baselines:
                        difference = losses[i, :, 0] - losses[base, :, 0]
                        lo, hi = np.quantile(difference[bootstrap].mean(axis=1), [0.025, 0.975])
                        primary = base == 0 and (name, n, order, method) == ("precise", 16, "sorted", "stratified")
                        contrasts.writerow((name, n, order, method, *cell_names[base], difference.mean(), lo, hi, int(primary)))


def run(config, out):
    cfg = json.loads(config.read_text())
    out.mkdir(parents=True, exist_ok=True)
    fixtures(cfg, out)
    tracking(cfg, out)
    manifest = {"python": platform.python_version(), "numpy": np.__version__, "generator": "PCG64",
                "seed_derivation": "SeedSequence([master, purpose, *integer coordinates])", "config": cfg}
    (out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=HERE / "config.json")
    parser.add_argument("--out", type=Path, default=HERE / "evidence")
    args = parser.parse_args()
    run(args.config, args.out)
