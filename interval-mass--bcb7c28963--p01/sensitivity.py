"""Post hoc sensitivity analysis. Read the frozen primary observations directly."""
import argparse
from bisect import bisect_left
from collections import defaultdict
import csv
import gzip
import json
import math
from pathlib import Path
import random
import statistics

import numpy as np
from scipy.optimize import minimize

from experiment import GRID, LAWS, measure, true_cdf
from interval_mass import cdf, fit

HERE = Path(__file__).resolve().parent
CALENDARS = ("synchronous", "five_late", "five_early", "independent",
             "informative", "permuted_informative")


def read_samples():
    groups = defaultdict(dict)
    with gzip.open(HERE/"results"/"raw.csv.gz", "rt") as stream:
        for row in csv.DictReader(stream):
            key = row["law"], int(row["replicate"])
            i = int(row["subject"])
            item = groups[key].setdefault(i, {"time": float(row["T"])})
            item[row["schedule"]] = float(row["offset"])
    return groups


def schedule(calendar, phase):
    if calendar in ("synchronous", "five_late", "five_early"):
        shift = {"synchronous": 0, "five_late": phase, "five_early": -phase}[calendar]
        return [0, 3+shift, 6+shift, 9+shift, 12]
    return [0] + [p for k in range(4) if 0 < (p := phase + 3*k) < 12] + [12]


def verify_limited(rows, law):
    """Build the maximal cells by brute force and fit by constrained minimization."""
    endpoints = sorted({x for pair in rows for x in pair})
    atoms = list(zip(endpoints, endpoints[1:]))
    signatures = [set(i for i, (l, r) in enumerate(rows) if l < b <= r) for a, b in atoms]
    maximal = [pair for pair, group in zip(atoms, signatures)
               if group and not any(group < other for other in signatures)]
    a = np.asarray([[l <= x and y <= r for x, y in maximal] for l, r in rows], float)

    def fun(p):
        q = a @ p
        if np.any(q <= 0):
            return math.inf
        return -np.mean(np.log(q))

    def jac(p):
        return -(a.T @ (1 / (a @ p))) / len(rows)

    k = len(maximal)
    solved = minimize(fun, np.ones(k)/k, jac=jac, method="SLSQP",
                      bounds=[(0, 1)]*k, constraints=[{"type": "eq",
                      "fun": lambda p: p.sum()-1, "jac": lambda p: np.ones(k)}],
                      options={"ftol": 1e-14, "maxiter": 2000})
    if not solved.success:
        raise RuntimeError(solved.message)
    p = np.maximum(solved.x, 0)
    p /= p.sum()
    em = fit(rows)
    assert em["cells"] == maximal
    assert not em["converged"]
    independent = {"mass": p.tolist(), "cells": maximal}
    cdf_shift, error_shift = [], []
    for t in GRID:
        ref, new = cdf(em, t)[1], cdf(independent, t)[1]
        cdf_shift.append(abs(new-ref))
        truth = true_cdf(t, law)
        error_shift.append(abs(new-truth)-abs(ref-truth))
    improvement = -fun(p) - em["loglik"]/len(rows)
    gap = max(0., float(max(-jac(p))-1.))
    if not (-1e-12 <= improvement <= em["gap"] + 1e-12 and gap <= 1e-7):
        raise ArithmeticError(f"refit certificate failure: {improvement}, {gap}")
    return {"em_gap": em["gap"], "slsqp_gap": gap, "mean_loglik_gain": improvement,
            "max_cumulative_change": float(max(abs(np.cumsum(p - em["mass"])))),
            "max_grid_cdf_change": max(cdf_shift), "iae_change": statistics.fmean(error_shift)}


def run(dest):
    dest.mkdir(parents=True, exist_ok=True)
    metrics, limited = [], []
    for (law, rep), subjects in sorted(read_samples().items()):
        group = [subjects[i] for i in sorted(subjects)]
        shuffled = [x["informative"] for x in group]
        random.Random(90123 + rep).shuffle(shuffled)
        for cal in CALENDARS:
            rows, visits = [], []
            for sample, perm in zip(group, shuffled):
                phase = (perm if cal == "permuted_informative" else
                         sample["informative"] if cal == "informative" else sample["independent"])
                v = schedule(cal, phase)
                index = bisect_left(v, sample["time"])
                rows.append((v[index-1], v[index]))
                visits.append(len(v))
            result = measure(rows, law, regional=True)
            metrics.append({"law": law, "replicate": rep, "calendar": cal,
                            "planned_visits": sum(visits)/len(visits), **result})
            if cal == "independent" and not result["converged"]:
                limited.append({"law": law, "replicate": rep, **verify_limited(rows, law)})
    summary = []
    for law in LAWS:
        for cal in CALENDARS:
            part = [r for r in metrics if r["law"] == law and r["calendar"] == cal]
            diffs = [r["difference"] for r in part]
            row = {"law": law, "calendar": cal, "replicates": len(part)}
            for field in ("planned_visits", "width", "midpoint_iae", "turnbull_iae",
                          "difference", "early", "interior", "late"):
                row[field] = statistics.fmean(r[field] for r in part)
            row["mcse"] = statistics.stdev(diffs)/math.sqrt(len(part))
            row["midpoint_wins"] = sum(d > 0 for d in diffs)
            row["unconverged"] = sum(not r["converged"] for r in part)
            summary.append(row)
    with (dest/"sensitivity-replicates.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=metrics[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(metrics)
    for name, data in (("sensitivity-summary", summary), ("limited-refits", limited)):
        (dest/f"{name}.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
