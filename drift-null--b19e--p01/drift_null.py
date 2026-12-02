"""Frequency stability from contiguous, uniformly spaced fractional-frequency observations."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path
import sys
import tempfile
from decimal import Decimal, DecimalException, localcontext
from statistics import median

import numpy as np

N, CADENCE, SIGMA = 192, 2.0, 1e-11
FACTORS = (1, 4, 16, 48, 64)
CONDITIONS = {"noise": (0.0, 0.0), "ramp": (5e-13, 0.0), "curve": (0.0, 2e-15)}
METHODS = (("oavar", 2, 2), ("ohvar", 3, 6))


def estimates(y, m):
    """All starts along last axis. A batch and a single record use identical arithmetic."""
    data = np.asarray(y, dtype=np.longdouble)
    n = data.shape[-1]
    if m < 1 or 2*m > n:
        raise ValueError(f"m={m} requires at least {2*m} samples (received {n})")
    if not np.all(np.isfinite(data)):
        raise ValueError("fractional frequencies must be finite")
    centered = data - data[..., :1]
    zero = np.zeros_like(centered[..., :1])
    phase = np.concatenate((zero, np.cumsum(centered, axis=-1)), axis=-1)
    averages = (phase[..., m:] - phase[..., :-m]) / m
    first = averages[..., m:] - averages[..., :-m]
    def mean_square(differences, norm):
        variance = np.mean(differences**2, axis=-1) / norm
        if np.any((variance == 0) & np.any(differences != 0, axis=-1)):
            raise ValueError("nonzero variance is below the supported numeric range")
        return variance

    result = {"oavar": mean_square(first, 2)}
    if 3*m <= n:
        second = first[..., m:] - first[..., :-m]
        result["ohvar"] = mean_square(second, 6)
    return result


def prediction(n, dt, sigma, a, q, m, name):
    """Closed form for iid frequency noise plus a*t + q*t² on a centered grid."""
    tau = m*dt
    if name == "ohvar":
        excess = (2*q*tau**2)**2 / 6
    else:
        starts = n - 2*m + 1
        center_variance = dt**2 * (starts**2 - 1) / 12
        excess = ((a*tau)**2 + (2*q*tau)**2*center_variance) / 2
    return sigma**2/m + excess


def read_trace(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames not in (["time_s", "fractional_frequency"], ["time_s", "phase_s"]):
            raise ValueError("expected time_s and fractional_frequency or phase_s")
        field = reader.fieldnames[1]
        times, samples = [], []
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError
                stamp = Decimal(row["time_s"])
                value = Decimal(row[field])
                if not stamp.is_finite() or not value.is_finite():
                    raise ValueError
            except (ValueError, DecimalException):
                raise ValueError(f"expected two finite numeric fields at line {reader.line_num}") from None
            times.append(stamp)
            samples.append(value)
    if len(times) < (3 if field == "phase_s" else 2):
        raise ValueError("at least two frequency intervals or three phase timestamps are required")
    with localcontext() as ctx:
        ctx.prec = max(34, max(len(x.as_tuple().digits) for x in times + samples) + 6)
        try:
            steps = [b-a for a, b in zip(times, times[1:])]
            dt = median(steps)
            if dt <= 0 or any(abs(x-dt) > dt * Decimal("1e-7") for x in steps):
                raise ValueError("timestamps must strictly increase on a uniform grid (rtol=1e-7)")
            if field == "phase_s":
                samples = [(b-a)/step for a,b,step in zip(samples,samples[1:],steps)]
            values = [np.longdouble(str(x)) for x in samples]
            if any(y == 0 and original != 0 for y,original in zip(values, samples)):
                raise ValueError("nonzero input is below the supported numeric range")
            seconds = float(dt)
        except (DecimalException, OverflowError) as error:
            raise ValueError("time or sample magnitude exceeds numeric range") from error
    if not math.isfinite(seconds) or seconds <= 0 or not np.all(np.isfinite(values)):
        raise ValueError("time step and converted observations must fit the numeric range")
    return values, seconds


def analyze(path, factors):
    values, dt = read_trace(path)
    if not factors:
        factors = [2**k for k in range(len(values).bit_length()) if 2*(2**k) <= len(values)]
    rows = []
    for m in factors:
        results = estimates(values, m)
        for name, blocks, _ in METHODS:
            if name in results:
                tau, variance = m*dt, float(results[name])
                if variance == 0 and results[name] != 0:
                    raise ValueError("nonzero variance is below the binary64 output range")
                if not math.isfinite(tau) or not math.isfinite(variance):
                    raise ValueError("time scale or variance cannot be represented by a finite output")
                rows.append([m, tau, name, len(values)-blocks*m+1, variance])
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["m", "tau_s", "method", "terms", "variance"])
    writer.writerows(rows)


def write_csv(path, fields, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def run_study(dest, seed, repetitions):
    if repetitions < 2 or seed < 0:
        raise ValueError("choose a nonnegative seed and at least two independent records")
    rng = np.random.Generator(np.random.PCG64(seed))
    base = rng.normal(0, SIGMA, (repetitions, N))
    times = (np.arange(N) - (N-1)/2) * CADENCE
    summary, trial_rows, paired = [], [], []
    baseline = {}
    for condition, (a, q) in CONDITIONS.items():
        y = base + a*times + q*times**2
        if condition == "ramp":
            write_csv(dest/"example-ramp.csv", ["time_s", "fractional_frequency"], zip(times, y[0]))
        for m in FACTORS:
            stats = estimates(y, m)
            if condition == "noise":
                baseline[m] = stats["ohvar"]
            elif condition == "ramp":
                residual = np.max(np.abs(stats["ohvar"]-baseline[m]))/(SIGMA**2/m)
                paired.append([m, float(residual)])
            trial_rows.extend((condition, m, i, float(av), float(hv))
                              for i, (av, hv) in enumerate(zip(stats["oavar"], stats["ohvar"])))
            for name, blocks, _ in METHODS:
                values = stats[name]
                mean = float(np.mean(values))
                sd = float(np.std(values, ddof=1))
                se = sd/math.sqrt(repetitions)
                theory = prediction(N, CADENCE, SIGMA, a, q, m, name)
                summary.append([condition, m, CADENCE*m, name, N-blocks*m+1,
                                theory, mean, sd, se, (mean-theory)/se, sd/mean])
    with gzip.GzipFile(filename=str(dest/"trials.csv.gz"), mode="wb", mtime=0) as gz:
        with io.TextIOWrapper(gz, newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["condition", "m", "record", "oavar", "ohvar"])
            writer.writerows(trial_rows)
    write_csv(dest/"summary.csv", ["condition", "m", "tau_s", "method", "terms", "expected",
              "mean", "sd", "mc_se", "error_in_se", "relative_sd"], summary)
    write_csv(dest/"paired-ramp.csv", ["m", "max_abs_delta_over_noise_floor"], paired)
    config = dict(seed=seed, repetitions=repetitions, samples=N, dt_s=CADENCE,
                  sigma=SIGMA, factors=FACTORS, conditions_a_q=CONDITIONS, generator="PCG64",
                  numpy=np.__version__, python=sys.version.split()[0])
    (dest/"model.json").write_text(json.dumps(config, indent=2)+"\n")
    worst = max(abs(row[-2]) for row in summary)
    change = max(row[1] for row in paired)
    return f"{len(summary)} cells; max |mean - prediction| / MC SE = {worst:.4f}\nMaximum paired ramp OHVAR change / noise floor = {change:.4g}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    single = commands.add_parser("analyze", help="analyze one uniformly sampled CSV")
    single.add_argument("input", type=Path)
    single.add_argument("--m", type=int, nargs="+", help="positive whole sampling intervals (default: powers of two)")
    study = commands.add_parser("study", help="generate trial data and analytic comparisons")
    study.add_argument("directory", type=Path, help="new output directory")
    study.add_argument("--seed", type=int, default=20261201)
    study.add_argument("--records", type=int, default=1024)
    args = parser.parse_args()
    try:
        if args.command == "analyze":
            analyze(args.input, args.m)
        else:
            if args.directory.exists():
                raise ValueError(f"output directory already exists: {args.directory}")
            with tempfile.TemporaryDirectory(dir=args.directory.parent) as staging:
                result = Path(staging)/"result"
                result.mkdir()
                message = run_study(result, args.seed, args.records)
                result.rename(args.directory)
            print(message)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
