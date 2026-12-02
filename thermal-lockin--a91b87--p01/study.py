"""Run a thermal-lockin simulation or reproduce the registered experiment."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path

import numpy as np

from lockin import METHODS, infer, temperature


SEED = 71291
KAPPA = 8e-7
PERIOD = 86400.0
DAMPING_DEPTH = math.sqrt(KAPPA * PERIOD / math.pi)
HEADER = ["case", "q", "kappa_true_m2_s", "period_s", "shallow_m", "deep_m",
          "cycles", "samples_per_cycle", "noise_K", "deep_clock_s", "offset1_K",
          "offset2_K", "seed", "trial", "method", "estimate_m2_s", "status"]


def simulate(kappa, period, shallow, deep, cycles, samples, noise, clock,
             offset1, offset2, seed, trial):
    rng = np.random.default_rng(np.random.SeedSequence([seed, trial]))
    phase = rng.uniform(0, 2 * math.pi)
    n = math.ceil(cycles * samples)
    times = np.arange(n) * (period / samples)
    clean = np.array([temperature(times, shallow, kappa, period, 8.0, phase) + offset1,
                      temperature(times + clock, deep, kappa, period, 8.0, phase) + offset2])
    observed = clean + rng.normal(0, noise, clean.shape)
    return times, observed, infer(times, observed, deep - shallow, period)


def scenario(label, q, noise, samples, cycles, clock, trials, raw):
    by_method = {key: [] for key in METHODS}
    spacing = q * DAMPING_DEPTH
    for trial in range(trials):
        _, _, result = simulate(KAPPA, PERIOD, 0.0, spacing, cycles, samples, noise,
                                clock, 18.0, 24.0, SEED, trial)
        for method in METHODS:
            value, status = result[method]
            raw.writerow([label, q, KAPPA, PERIOD, 0.0, spacing, cycles, samples, noise,
                          clock, 18.0, 24.0, SEED, trial, method, value, status])
            by_method[method].append(None if value is None else abs(value / KAPPA - 1))
    rows = []
    for method, errors in by_method.items():
        valid = [e for e in errors if e is not None]
        rows.append(dict(case=label, q=q, noise_K=noise, samples_per_cycle=samples,
                         cycles=cycles, deep_clock_s=clock, method=method, trials=trials,
                         valid=len(valid), within_15pct=sum(e <= .15 for e in valid),
                         median_relative_error=float(np.median(valid)) if valid else None,
                         p95_relative_error=float(np.quantile(valid, .95)) if valid else None))
    return rows


def benchmark(out):
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    experiments = [
        ("H1", 1., .15, 24, 4, 0., 256),
        ("H2", 7.2, 0., 24, 4, 0., 64),
        ("H3", 1., 0., 2, 4, 0., 64),
        ("clock_60min", 1., .15, 24, 4, 3600., 256),
        ("short_window", 1., .15, 24, .25, 0., 256),
    ]
    experiments += [("sweep", q, sig, n, 4, 0., 64) for q in (.1, .5, 1., 2., 4., 6., 7.2)
                    for sig in (0., .15, .6) for n in (4, 24)]
    with (out / "trials.csv.gz").open("wb") as stream:
        with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as zipped:
            with io.TextIOWrapper(zipped, encoding="utf8", newline="") as table:
                raw = csv.writer(table)
                raw.writerow(HEADER)
                for exp in experiments:
                    summary.extend(scenario(*exp, raw))
    with (out / "summary.csv").open("w", newline="") as table:
        writer = csv.DictWriter(table, fieldnames=summary[0].keys())
        writer.writeheader()
        writer.writerows(summary)
    for row in summary:
        if row["case"] != "sweep":
            print(f"{row['case']:14s} {row['method']:14s} "
                  f"within 15% {row['within_15pct']:3d}/{row['trials']} "
                  f"valid {row['valid']:3d} median relative error {row['median_relative_error']}")


def run(args):
    numbers = [args.kappa, args.period_hours, args.shallow_m, args.deep_m, args.cycles,
               args.noise, args.clock_minutes, *args.offsets]
    if not all(map(math.isfinite, numbers)) or not (
            args.kappa > 0 and args.period_hours > 0 and 0 <= args.shallow_m < args.deep_m
            and args.cycles > 0 and args.samples > 0 and args.cycles * args.samples >= 2
            and args.noise >= 0 and args.seed >= 0):
        raise ValueError("use finite values, positive period/diffusivity/record length, "
                         "0 <= shallow < deep, nonnegative noise/seed, and at least two samples")
    t, y, estimates = simulate(args.kappa, args.period_hours * 3600, args.shallow_m,
                               args.deep_m, args.cycles, args.samples, args.noise,
                               args.clock_minutes * 60, *args.offsets, args.seed, 0)
    if args.trace:
        np.savetxt(args.trace, np.column_stack([t, y.T]), delimiter=",",
                   header="time_s,shallow_K_relative,deep_K_relative", comments="")
    print(json.dumps({"synthetic_kappa_m2_s": args.kappa, "n_samples_per_probe": len(t),
                      "estimates": {m: {"kappa_m2_s": v, "status": s}
                                    for m, (v, s) in estimates.items()}}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    one = modes.add_parser("run", help="simulate and invert a pair of temperature traces")
    one.add_argument("--kappa", type=float, default=KAPPA, help="truth in m²/s")
    one.add_argument("--period-hours", type=float, default=24)
    one.add_argument("--shallow-m", type=float, default=0)
    one.add_argument("--deep-m", type=float, default=DAMPING_DEPTH)
    one.add_argument("--cycles", type=float, default=4)
    one.add_argument("--samples", type=int, default=24, help="uniform samples per cycle")
    one.add_argument("--noise", type=float, default=.15, help="independent Gaussian SD in K")
    one.add_argument("--clock-minutes", type=float, default=0, help="deep probe samples later")
    one.add_argument("--offsets", nargs=2, type=float, default=[18., 24.])
    one.add_argument("--seed", type=int, default=SEED)
    one.add_argument("--trace", type=Path, help="optional CSV path for the two observed records")
    bench = modes.add_parser("benchmark", help="reproduce the registered and exploratory runs")
    bench.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "benchmark":
            benchmark(args.out)
        else:
            run(args)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
