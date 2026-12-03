"""Compare IR baseline fits against finite-window Gaussian band areas."""

import argparse
import csv
from collections import defaultdict
from math import erf, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.integrate import trapezoid
from scipy.linalg import solveh_banded


# (peak absorbance, centre in cm^-1, standard deviation in cm^-1).
CASES = {
    "separated": ([(.35, 1120, 14), (.26, 1370, 20)], (1050, 1470)),
    "overlap": ([(.35, 1210, 24), (.26, 1242, 24)], (1105, 1355)),
    "edge": ([(.38, 806, 21)], (800, 912)),
}
GRIDS = ("uniform", "warped")
SEED_START = 1701
NSEEDS = 12


def grid(kind, count=361):
    t = np.linspace(0, 1, count)
    if kind == "mirrored":
        left = grid("warped", count)
        return left[0] + left[-1] - left[::-1]
    if kind == "warped":
        t = .12 * t + .88 * t ** 2
    elif kind != "uniform":
        raise ValueError("Unknown grid")
    return 800 + 1000 * t


def gaussian_area(peaks, low, high):
    total = 0.
    for height, centre, sigma in peaks:
        factor = sqrt(2) * sigma
        fraction = erf((high - centre) / factor) - erf((low - centre) / factor)
        total += height * sigma * sqrt(pi / 2) * fraction
    return total


def ordered(x, y):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.ndim != 1 or y.shape != x.shape or len(x) < 2:
        raise ValueError("Expected matching 1D arrays with at least two observations")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("Spectrum contains a non-finite value")
    delta = np.diff(x)
    if np.all(delta < 0):
        return x[::-1], y[::-1]
    if not np.all(delta > 0):
        raise ValueError("Wavenumbers must be strictly monotone")
    return x, y


def integral(x, y, low, high):
    x, y = ordered(x, y)
    if not x[0] <= low < high <= x[-1]:
        raise ValueError("Integration bounds must be ordered and inside the spectrum")
    sub = x[(low < x) & (x < high)]
    points = np.r_[low, sub, high]
    return float(trapezoid(np.interp(points, x, y), x=points))


def asls(y, lam, p):
    """Second-difference AsLS using the lower bands of W + lambda D.T D."""
    y = np.asarray(y, dtype=float)
    if y.ndim != 1 or len(y) < 4 or not np.all(np.isfinite(y)):
        raise ValueError("AsLS requires at least four finite ordinates")
    if not np.isfinite(lam) or lam <= 0 or not 0 < p < .5:
        raise ValueError("Require lambda > 0 and 0 < p < 0.5 for positive bands")
    # A power-of-two scaling keeps the endpoint subtraction in range. Shifting
    # by an affine trend leaves D2 unchanged. A positive rescaling preserves
    # residual signs and multiplies the whole objective by a common factor.
    exponent = int(np.frexp(np.max(np.abs(y)))[1])
    scaled = np.ldexp(y, -exponent)
    chord = np.linspace(scaled[0], scaled[-1], len(y))
    residual = scaled - chord
    amplitude = np.max(np.abs(residual))
    if amplitude == 0:
        return y.copy()
    residual /= amplitude
    penalty = np.zeros((3, len(y)))
    penalty[0] = 6
    penalty[0, [0, 1, -2, -1]] = [1, 5, 5, 1]
    penalty[1, :-1] = -4
    penalty[1, [0, -2]] = -2
    penalty[2, :-2] = 1
    penalty *= lam
    weights = np.ones(len(y))
    for _ in range(50):
        lhs = penalty.copy()
        lhs[0] += weights
        estimate = solveh_banded(lhs, weights * residual, lower=True)
        if not np.all(np.isfinite(estimate)):
            raise ArithmeticError("AsLS solve produced a non-finite normalized baseline")
        updated = np.where(residual > estimate, p, 1 - p)
        if np.array_equal(weights, updated):
            with np.errstate(over="raise"):
                return np.ldexp(chord + amplitude * estimate, exponent)
        weights = updated
    raise ArithmeticError("AsLS weights failed to stabilize after 50 solves")


def estimates(x, y, lam, p):
    """Return three baselines aligned to the input order."""
    x, y = np.asarray(x), np.asarray(y)
    axis, data = ordered(x, y)
    uniform = np.linspace(axis[0], axis[-1], len(axis))
    regridded = asls(np.interp(uniform, axis, data), lam, p)
    fits = {
        "chord": np.interp(axis, axis[[0, -1]], data[[0, -1]]),
        "asls_index": asls(data, lam, p),
        "asls_uniform": np.interp(axis, uniform, regridded),
    }
    if x[0] > x[-1]:
        return {name: value[::-1] for name, value in fits.items()}
    return fits


def simulate(x, peaks, seed):
    t = (x - 800) / 1000
    background = .08 + .045 * t + .038 * np.sin(2 * pi * t - .4)
    signal = sum(h * np.exp(-.5 * ((x - c) / s) ** 2) for h, c, s in peaks)
    noise = np.random.default_rng(seed).normal(0, .003, len(x))
    return background + signal + noise, background, signal


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v, ".10g") if isinstance(v, float) else v
                             for k, v in row.items()})


def run(out, lam, p, seeds):
    if seeds < 1:
        raise ValueError("At least one seed is required")
    rows, exemplar = [], []
    for case, (peaks, (low, high)) in CASES.items():
        truth = gaussian_area(peaks, low, high)
        for sampling in GRIDS:
            x = grid(sampling)
            for seed in range(SEED_START, SEED_START + seeds):
                y, background, signal = simulate(x, peaks, seed)
                fits = estimates(x, y, lam, p)
                fits["known_baseline"] = background
                for method, fitted in fits.items():
                    area = integral(x, y - fitted, low, high)
                    rmse = sqrt(integral(x, (fitted-background)**2, x[0], x[-1]) /
                                (x[-1]-x[0]))
                    rows.append(dict(case=case, grid=sampling, seed=seed, method=method,
                                     lambda_=lam, p=p, low=low, high=high, truth=truth,
                                     area=area, error_pct=100*(area-truth)/truth,
                                     baseline_rmse=rmse))
                if case == "edge" and sampling == "warped" and seed == SEED_START:
                    for i in range(len(x)):
                        exemplar.append(dict(wavenumber=x[i], absorbance=y[i],
                                             peak_signal=signal[i],
                                             **{k: v[i] for k, v in fits.items()}))
    groups = defaultdict(list)
    for row in rows:
        groups[row["case"], row["grid"], row["method"]].append(row)
    summary = []
    for (case, sampling, method), group in groups.items():
        errors = np.array([r["error_pct"] for r in group])
        summary.append(dict(case=case, grid=sampling, method=method, n=len(group),
                            median_error_pct=np.median(errors),
                            median_abs_error_pct=np.median(abs(errors)),
                            max_abs_error_pct=max(abs(errors)),
                            median_baseline_rmse=np.median([r["baseline_rmse"] for r in group])))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "runs.csv", rows)
    write_csv(out / "summary.csv", summary)
    write_csv(out / "edge_trace.csv", exemplar)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--lambda", dest="lam", type=float, default=1e5)
    parser.add_argument("--p", type=float, default=.01)
    parser.add_argument("--seeds", type=int, default=NSEEDS)
    args = parser.parse_args()
    try:
        count = run(args.out, args.lam, args.p, args.seeds)
    except (ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    print(f"{count} case/grid/seed/method rows written to {args.out}")


if __name__ == "__main__":
    main()
