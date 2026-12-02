"""Block bootstrap intervals for the mean of a regularly spaced series."""
import argparse
import csv
from dataclasses import asdict, dataclass
import json
from math import frexp, ldexp, sqrt
from pathlib import Path

import numpy as np


@dataclass
class Interval:
    mean: float
    lower: float
    upper: float
    bootstrap_center: float
    bootstrap_se: float
    available_blocks: int
    blocks_per_draw: int


def block_means(values, length, method):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or len(x) < 2 or not np.isfinite(x).all():
        raise ValueError("provide at least two finite observations in one dimension")
    if length < 1 or length > len(x) or len(x) % length:
        raise ValueError(f"block length must be a positive divisor of n={len(x)}")
    if method == "iid":
        if length != 1:
            raise ValueError("iid resampling requires length 1")
        return x
    if method == "fixed":
        return x.reshape(-1, length).mean(axis=1)
    if method == "moving":
        windows = np.lib.stride_tricks.sliding_window_view(x, length)
        return windows.mean(axis=1)
    raise ValueError("method must be iid, fixed or moving")


def bootstrap(values, length, method, draws, rng, confidence=0.95):
    if draws < 2 or not 0 < confidence < 1:
        raise ValueError("draws must be >=2 and confidence must lie between 0 and 1")
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or values.size < 2 or not np.isfinite(values).all():
        raise ValueError("provide at least two finite observations in one dimension")
    magnitude = float(np.max(np.abs(values)))
    exponent = frexp(magnitude)[1]
    # Scaling by a power of two preserves binary significands and protects the
    # squared-deviation calculation at both very large and very small units.
    unit_shift = exponent if abs(exponent) > 450 else 0
    if unit_shift:
        values = np.ldexp(values, -unit_shift)
    pool = block_means(values, length, method)
    blocks = len(values) // length
    # Chunk index generation so memory scales with a bounded number of resampled blocks.
    batch_size = max(1, 250_000 // blocks)
    resampled = np.empty(draws)
    for i in range(0, draws, batch_size):
        size = min(batch_size, draws - i)
        index = rng.integers(len(pool), size=(size, blocks))
        resampled[i:i + size] = pool[index].mean(axis=1)
    center = float(pool.mean())
    tail = (1 - confidence) / 2
    qlow, qhigh = np.quantile(resampled - center, [tail, 1 - tail], method="linear")
    mean = float(np.mean(values))
    summary = [mean, mean-qhigh, mean-qlow, center, pool.std(ddof=0) / sqrt(blocks)]
    try:
        restored = [ldexp(float(value), unit_shift) for value in summary]
    except OverflowError as exc:
        raise ValueError("interval lies outside the finite float range in the original units") from exc
    return Interval(*restored, len(pool), blocks)


def oracle_se(n, rho):
    if n < 1 or not abs(rho) < 1:
        raise ValueError("require n >= 1 and |rho| < 1")
    lag = np.arange(1, n)
    factor = 1 + 2 * np.sum((1 - lag / n) * np.power(float(rho), lag))
    return sqrt(float(factor) / n)


def stationary_series(n, rho, rng):
    if n < 1 or not abs(rho) < 1:
        raise ValueError("require n >= 1 and |rho| < 1")
    x = rng.standard_normal(n)
    innovation_sd = sqrt(1 - rho**2)
    for i in range(1, n):
        x[i] = rho * x[i - 1] + innovation_sd * x[i]
    return x


def read_series(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["x"]:
            raise ValueError("CSV must have one column with header x")
        values = []
        for row in reader:
            if None in row or not row["x"]:
                raise ValueError(f"invalid row on CSV line {reader.line_num}")
            values.append(float(row["x"]))
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="one numeric column headed x, in time order")
    parser.add_argument("--method", choices=("iid", "fixed", "moving"), default="moving")
    parser.add_argument("--length", type=int, default=1, help="positive divisor of sample size")
    parser.add_argument("--draws", type=int, default=1999)
    parser.add_argument("--seed", type=int, default=1845)
    parser.add_argument("--confidence", type=float, default=0.95)
    args = parser.parse_args()
    try:
        values = read_series(args.csv)
        interval = bootstrap(values, args.length, args.method, args.draws,
                             np.random.default_rng(args.seed), args.confidence)
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"input error: {exc}\n")
    print(json.dumps(asdict(interval), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
