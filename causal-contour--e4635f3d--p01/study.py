"""Budget-matched inverse Laplace study for three known causal fronts."""
import argparse
import csv
import json
import math
import platform
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mpmath as m

METHODS = ("talbot", "dehoog", "stehfest")
MODELS = ("decay", "ring", "diffusion")
OFFSETS = (".001", ".00316227766", ".01", ".0316227766", ".1", ".316227766", "1", "3.16227766")
FIELDS = ("family", "delay", "offset", "time", "zone", "split", "budget", "path",
          "method", "degree", "calls", "work_dps", "seconds", "truth", "estimate",
          "peak", "scaled_abs_error", "log10_error", "scaled_preleak", "status")


def transform(family, s):
    if family == "decay":
        return 1 / (s + 1)
    if family == "ring":
        return 12 / ((s + m.mpf(".5"))**2 + 144)
    return m.exp(-m.sqrt(s)) / s


def truth(family, u):
    if u < 0:
        return m.mpf(0)
    if u == 0:
        return m.mpf(".5") if family == "decay" else m.mpf(0)
    if family == "decay":
        return m.exp(-u)
    if family == "ring":
        return m.exp(-u/2) * m.sin(12*u)
    return m.erfc(1 / (2*m.sqrt(u)))


def peak(family):
    if family == "ring":
        return truth(family, m.atan(24)/12)
    return m.mpf(1)


def sample(spec):
    family, delay, offset, budget, method, path = spec
    # Preserve decimal inputs and reference values beyond the automatic work precision.
    m.mp.dps = max(100, 2*budget + 40)
    a, u = m.mpf(delay), m.mpf(offset)
    t = a + u
    exact, scale = truth(family, u), peak(family)
    degree = {"talbot": budget, "dehoog": (budget-1)//2, "stehfest": (budget//2)*2}[method]
    calls, precision = 0, 0

    def callback(s):
        nonlocal calls, precision
        calls += 1
        precision = m.mp.dps
        g = transform(family, s)
        return m.exp(-a*s)*g if path == "raw" and a else g

    # The compact contour inversion has no t=0 entry point. Use the declared
    # trace at the origin in both paths and separate all front rows from scoring.
    started = time.perf_counter()
    if t == 0 or (path == "shift" and u <= 0):
        estimate = exact
        status = "analytic_boundary" if u == 0 else "analytic_support"
        degree = 0
    else:
        try:
            estimate = m.invertlaplace(callback, t if path == "raw" else u,
                                       method=method, degree=degree)
            status = "numeric" if m.isfinite(estimate) else "nonfinite"
        except (ArithmeticError, ValueError) as exc:
            estimate, status = m.nan, "failure_" + type(exc).__name__
        finally:
            m.mp.dps = max(100, 2*budget + 40)
    elapsed = time.perf_counter() - started
    err = abs(estimate-exact)/scale
    split = ("control" if a == 0 else
             "joint_holdout" if family == "diffusion" and a == 4 else
             "family_holdout" if family == "diffusion" else
             "delay_holdout" if a == 4 else "development")
    fmt = lambda x: m.nstr(x, 16)
    return dict(zip(FIELDS, (family, delay, offset, fmt(t), "pre" if u < 0 else
            "post" if u > 0 else "front", split, budget, path, method, degree, calls,
            precision, f"{elapsed:.8g}", fmt(exact), fmt(estimate), fmt(scale), fmt(err),
            fmt(m.log10(err)) if err else "-inf", fmt(err) if u < 0 else "", status)))


def decimal_param(value):
    try:
        n = m.mpf(value)
        if n < 0 or not m.isfinite(n):
            raise ValueError
    except ValueError:
        raise argparse.ArgumentTypeError("enter a finite nonnegative delay")
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--delays", nargs="+", type=decimal_param, default=["0", ".25", "1", "4"])
    p.add_argument("--families", nargs="+", choices=MODELS, default=MODELS)
    p.add_argument("--budgets", nargs="+", type=int, default=[64, 128, 256])
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if any(not 8 <= b <= 512 for b in args.budgets) or not 1 <= args.jobs <= 32:
        p.error("budgets must be in 8..512 and jobs in 1..32")
    if any(len(set(group)) != len(group) for group in [args.families, args.budgets, list(map(m.mpf, args.delays))]):
        p.error("duplicate family, budget or delay")
    args.out.mkdir(parents=True, exist_ok=True)
    specs = [(f, a, d, n, alg, path)
             for n in args.budgets for a in args.delays for f in args.families
             for d in [*("-"+x for x in reversed(OFFSETS)), "0", *OFFSETS]
             if m.mpf(a)+m.mpf(d) > 0 or m.mpf(a) == m.mpf(d) == 0
             for alg in METHODS for path in ("raw", "shift")]
    data_path = args.out / "samples.csv"
    tmp_path = args.out / "samples.csv.partial"
    started = time.perf_counter()
    with tmp_path.open("w", newline="") as stream, ProcessPoolExecutor(args.jobs) as pool:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        for row in pool.map(sample, specs, chunksize=4):
            writer.writerow(row)
    tmp_path.replace(data_path)
    meta = {"families":list(args.families), "delays":args.delays, "budgets":args.budgets,
            "positive_offsets":OFFSETS, "python":platform.python_version(),
            "mpmath":m.__version__, "jobs":args.jobs, "rows":len(specs),
            "elapsed_seconds":round(time.perf_counter()-started,2)}
    (args.out/"run.json").write_text(json.dumps(meta, indent=2)+"\n")
    print(f"{len(specs)} rows → {data_path} ({meta['elapsed_seconds']} s)")


if __name__ == "__main__":
    main()
