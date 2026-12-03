"""Post-review sensitivity analysis over every integer cycle within the V1 bounds."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np

from heat import FIELDS, METHODS, advance, exact, initial, rates, stages
from study import write_csv


def config_minima(n, horizon, total):
    """Evaluate every integer with the complete discrete spectrum and Parseval weights."""
    u0 = initial(n)
    powers = abs(np.fft.rfft(u0))**2
    powers[:, 1:-1] *= 2
    powers /= powers.sum(axis=1, keepdims=True)
    lam = rates(n)
    target = np.exp(-total*lam)
    rows = []
    for method, s, nu in METHODS:
        base = stages(n, s, nu)[::-1]
        cycles = np.arange(math.ceil(total/base.sum()), math.ceil(32*total/base.sum())+1)
        factors = np.ones((len(cycles), len(lam)))
        for dt in base:
            factors *= 1-(dt*total/base.sum())*lam[None, :]/cycles[:, None]
        modal_differences = factors ** cycles[:, None] - target
        errors = np.sqrt((modal_differences**2) @ powers.T)
        for f, field in enumerate(FIELDS):
            for tolerance in (0.01, 0.0001):
                good = np.flatnonzero(errors[:, f] <= tolerance)
                first = good[0] if len(good) else None
                count = int(cycles[first]) if first is not None else None
                rows.append(dict(n=n, horizon=horizon, total=total, field=field, tolerance=tolerance,
                                 method=method, stages=s, damping=nu, first_cycle=int(cycles[0]),
                                 last_cycle=int(cycles[-1]), tested_counts=len(cycles),
                                 cycles=count, calls=count*s if count is not None else None,
                                 modal_error=errors[first, f] if first is not None else None))
    return rows


def replay(row):
    n, t = row["n"], row["total"]
    u0 = initial(n)[FIELDS.index(row["field"])]
    base = stages(n, row["stages"], row["damping"])[::-1]
    steps = base * (t/(row["cycles"]*base.sum()))
    u, calls, peak = advance(u0, steps, row["cycles"])
    error = np.linalg.norm(u-exact(u0, t))/np.linalg.norm(u0)
    if calls != row["calls"] or error > row["tolerance"] or abs(error-row["modal_error"]) > 1e-8:
        raise ValueError(f"Failed real-space replay for {row!r}")
    return error, float(peak)


def audit(folder):
    with (folder / "matched.csv").open(newline="", encoding="utf-8") as src:
        original = list(csv.DictReader(src))
    configs = []
    for n in (64, 128):
        for label, t in (("fixed", .008), ("early", 4/n**2)):
            configs.extend(config_minima(n, label, t))
    write_csv(configs, folder / "dense-configs.csv")
    compared = []
    for old in original:
        n, horizon, field, tol = int(old["n"]), old["horizon"], old["field"], float(old["tolerance"])
        row = dict(n=n, horizon=horizon, total=float(old["total"]), field=field, tolerance=tol)
        matching = [r for r in configs if (r["n"], r["horizon"], r["field"], r["tolerance"])
                    == (n, horizon, field, tol) and r["cycles"] is not None]
        for method in ("Euler", "STS"):
            best = min((r for r in matching if r["method"] == method),
                       key=lambda r: (r["calls"], r["stages"], r["damping"]))
            error, peak = replay(best)
            for name in ("calls", "stages", "damping", "cycles", "modal_error"):
                row[f"{method}_{name}"] = best[name]
            row[f"{method}_replay_error"] = error
            row[f"{method}_field_peak"] = peak
            row[f"{method}_V1_calls"] = int(old[f"{method}_calls"])
            row[f"{method}_calls_saved_by_scan"] = row[f"{method}_V1_calls"] - best["calls"]
        row["ratio"] = row["Euler_calls"]/row["STS_calls"]
        row["changed_cost"] = any(row[m+"_calls_saved_by_scan"] != 0 for m in ("Euler", "STS"))
        row["changed_ranking"] = bool(np.sign(row["ratio"]-1) != np.sign(float(old["ratio"])-1))
        compared.append(row)
    write_csv(compared, folder / "dense-matched.csv")
    print(f"{len(compared)} dense comparisons, {len(configs)} configuration minima, {len(compared)*2} spatial replays")
    print(f"{sum(r['changed_cost'] for r in compared)} changed costs; "
          f"{sum(r['changed_ranking'] for r in compared)} changed rankings")
    for op, label in ((np.greater, "cheaper"), (np.equal, "tied"), (np.less, "dearer")):
        print("STS", label, sum(int(op(r["ratio"], 1)) for r in compared))
    for r in compared:
        if r["changed_ranking"] or (r["n"], r["horizon"], r["field"]) == (128, "fixed", "low"):
            print(r["n"], r["horizon"], r["field"], r["tolerance"],
                  "registered", r["Euler_V1_calls"], r["STS_V1_calls"], "dense", r["Euler_calls"],
                  r["STS_calls"], "replay errors", r["Euler_replay_error"], r["STS_replay_error"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"),
                        help="V1 result directory containing matched.csv, also receives dense outputs")
    audit(parser.parse_args().out)
