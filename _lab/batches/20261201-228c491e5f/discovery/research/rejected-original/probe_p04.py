"""One finite-sample probe for stationary unit-variance Gaussian AR(1)."""

import json
import platform

import numpy as np
import scipy
from scipy.stats import binomtest, norm, t


N = 96
REPEATS = 400
BOOTSTRAPS = 399
SEED = 2026120104
PHIS = (-0.50, 0.00, 0.50, 0.85)
BLOCKS = (4, 12)


def summarize(lower, upper):
    hits = (lower <= 0) & (upper >= 0)
    count = int(hits.sum())
    interval = binomtest(count, REPEATS).proportion_ci(method="wilson")
    return {
        "hits": count,
        "coverage": count / REPEATS,
        "wilson_95": [interval.low, interval.high],
        "mean_width": float(np.mean(upper - lower)),
    }


def probe_condition(phi, seed):
    series_seed, *block_seeds = seed.spawn(1 + len(BLOCKS))
    rng = np.random.default_rng(series_seed)
    samples = rng.standard_normal((REPEATS, N))
    innovation_sd = np.sqrt(1 - phi**2)
    for time in range(1, N):
        samples[:, time] = phi * samples[:, time - 1] + innovation_sd * samples[:, time]

    means = samples.mean(axis=1)
    iid_half = t.ppf(0.975, N - 1) * samples.std(axis=1, ddof=1) / np.sqrt(N)
    lags = np.arange(1, N)
    mean_var = (N + 2 * np.sum((N - lags) * phi**lags)) / N**2
    oracle_half = norm.ppf(0.975) * np.sqrt(mean_var)
    result = {
        "phi": phi,
        "mean_variance_oracle": float(mean_var),
        "iid_t": summarize(means - iid_half, means + iid_half),
        "oracle": summarize(means - oracle_half, means + oracle_half),
    }

    for block, block_seed in zip(BLOCKS, block_seeds, strict=True):
        assert N % block == 0
        rng = np.random.default_rng(block_seed)
        lowers = np.empty(REPEATS)
        uppers = np.empty(REPEATS)
        for i, sample in enumerate(samples):
            wrapped = np.concatenate((sample, sample[: block - 1]))
            block_means = np.lib.stride_tricks.sliding_window_view(wrapped, block).mean(axis=1)
            starts = rng.integers(N, size=(BOOTSTRAPS, N // block))
            resampled_means = block_means[starts].mean(axis=1)
            lowers[i], uppers[i] = np.quantile(resampled_means, [0.025, 0.975], method="linear")
        result[f"circular_percentile_l{block}"] = summarize(lowers, uppers)
    return result


def main():
    seeds = np.random.SeedSequence(SEED).spawn(len(PHIS))
    report = {
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "os": platform.system(),
            "architecture": platform.machine(),
        },
        "seed": SEED,
        "rng": "numpy.default_rng (PCG64), independent spawned streams",
        "n": N,
        "target_mean": 0,
        "marginal_variance": 1,
        "nominal_coverage": 0.95,
        "repeats_per_phi": REPEATS,
        "bootstraps_per_interval": BOOTSTRAPS,
        "block_lengths": list(BLOCKS),
        "conditions": [probe_condition(phi, seed) for phi, seed in zip(PHIS, seeds, strict=True)],
    }
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
