"""Paired 32-seed experiment. Requires SciPy only for the PCHIP baseline."""
import argparse
import csv
import json
import math
import random
from collections import defaultdict
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
from statistics import median

from scipy.interpolate import PchipInterpolator
from slewbound import solve

DURATION = 24
FAMILIES = ("smooth", "piecewise", "near_ceiling")
METHODS = ("midpoint", "locf", "linear", "pchip")
TOL = 1e-10 * 4 * DURATION


def trajectory(family, seed):
    rng = random.Random(seed)
    if family == "piecewise":
        knots = [rng.uniform(.7, 3.3) for _ in range(9)]
        def value(t):
            i = min(7, int(t//3))
            return knots[i] + (knots[i+1] - knots[i])*(t-3*i)/3
        return value, sum(1.5*(a+b) for a, b in pairwise(knots))
    phase = rng.uniform(0, 2*math.pi)
    center, amplitude = (2, .9) if family == "smooth" else (3.8, .18)
    def value(t):
        return center + amplitude*math.sin(t/2 + phase)
    truth = center*DURATION + 2*amplitude*(math.cos(phase) - math.cos(DURATION/2 + phase))
    return value, truth


def schedule(seed, jitter):
    rng = random.Random(1000 + seed)
    times = [0] + [round(i + jitter*rng.uniform(-1, 1), 6) for i in range(1, DURATION)] + [DURATION]
    return times, rng.randint(1, DURATION - 8)


def inspect(family, seed, jitter, removed):
    f, truth = trajectory(family, seed)
    all_times, start = schedule(seed, jitter)
    t = [x for i, x in enumerate(all_times) if not start <= i < start+removed]
    y = [f(x) for x in t]
    cert = solve(zip(map(str, t), map(str, y)), 0, 4, 1)
    lo, hi, mid, width = (float(cert[k]) for k in ("lower", "upper", "midpoint", "width"))
    hold = sum((v-u)*a for (u,v), a in zip(pairwise(t), y))
    linear = sum((v-u)*(a+b)/2 for (u,v), (a,b) in zip(pairwise(t), pairwise(y)))
    pchip = float(PchipInterpolator(t, y, extrapolate=False).integrate(t[0], t[-1]))
    # Audit emitted witnesses as traces, using the alternate endpoint-area identity.
    for side in ("lower", "upper"):
        total = Q(0)
        for i,g in enumerate(cert["gaps"]):
            points = g[side+"_curve"]
            assert points[0] == (Q(str(t[i])), Q(str(y[i])))
            assert points[-1] == (Q(str(t[i+1])), Q(str(y[i+1])))
            for (u,a),(v,b) in pairwise(points):
                assert v > u and abs(a-b) <= v-u and 0 <= a <= 4 and 0 <= b <= 4
                total += a*(v-u) + (b-a)*(v-u)/2
        assert total == cert[side]
    assert lo-TOL <= truth <= hi+TOL
    assert sum(g["width"] for g in cert["gaps"]) == cert["width"]
    row = dict(family=family, seed=seed, jitter=jitter, removed=removed, retained=len(t),
               truth=truth, lower=lo, upper=hi, width=width, midpoint=mid,
               locf=hold, linear=linear, pchip=pchip,
               largest_gap_share=float(max(g["width"] for g in cert["gaps"])/cert["width"]) if width else 0.)
    for method in METHODS:
        estimate = row[method]
        row[method+"_error"] = abs(estimate-truth)
        worst = max(abs(estimate-lo), abs(estimate-hi))
        assert worst + TOL >= width/2
        if method == "midpoint":
            assert abs(worst-width/2) <= TOL
    return row


def run(output):
    rows = []
    grouped = defaultdict(list)
    for family in FAMILIES:
        for seed in range(32):
            for jitter in (0., .4):
                prev = -1
                for removed in (0, 2, 8):
                    row = inspect(family, seed, jitter, removed)
                    assert row["width"]+TOL >= prev
                    prev = row["width"]
                    rows.append(row)
                    grouped[family].append(row)
    output.mkdir(parents=True, exist_ok=True)
    with (output/"runs.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    summary = {"cases":len(rows), "covered":sum(r["lower"]-TOL <= r["truth"] <= r["upper"]+TOL for r in rows),
               "midpoint_linear_ties":sum(abs(r["midpoint"]-r["linear"]) <= TOL for r in rows),
               "tolerance":TOL, "families":{}}
    for family, entries in grouped.items():
        summary["families"][family] = {
            method: {"median_abs_error":median(r[method+"_error"] for r in entries),
                     "max_abs_error":max(r[method+"_error"] for r in entries)}
            for method in METHODS}
    for removed in (0, 2, 8):
        group = [r for r in rows if r["removed"] == removed]
        summary["drop_"+str(removed)] = {k:median(r[k] for r in group) for k in ("width","largest_gap_share")}
    (output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, type=Path, help="output directory for runs.csv and summary.json")
    args = ap.parse_args()
    print(json.dumps(run(args.out), indent=2))
