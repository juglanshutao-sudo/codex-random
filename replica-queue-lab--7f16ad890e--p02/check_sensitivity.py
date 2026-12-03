"""Recompute diagnostics from seed rows and verify matched-marginal analytical moments."""

import argparse
import csv
import math
from pathlib import Path
from statistics import fmean, stdev


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_windows(path):
    rows = read(path / "diagnostics.csv")
    windows = read(path / "windows-by-seed.csv")
    blocks = read(path / "blocks-by-seed.csv")
    assert (len(rows), len(windows), len(blocks)) == (22, 144, 120)
    for item in rows:
        data = windows if item["kind"] == "window" else blocks
        paired = [r for r in data if all(r[k] == item[k] for k in ("rho", "corr", "warmup", "measured"))]
        assert {int(r["seed"]) for r in paired} == set(range(1001, 1013))
        x = [float(r["race_mean"]) for r in paired]
        m = fmean(x)
        w = 2.200985160082949 * stdev(x) / math.sqrt(12)
        assert math.isclose(float(item["lo95"]), m - w)
        assert math.isclose(float(item["hi95"]), m + w)
        exact = 33.25 if float(item["rho"]) == .65 else 50.
        assert math.isclose(float(item["exact"]), exact)
        acceptable = (m - w >= .9 * exact and m + w <= 1.1 * exact)
        assert (item["within_10pct_band"] == "True") == acceptable
        assert all(float(r["cold_minus_warm"]) <= 0 for r in paired)
        if item["warmup"] == "0":
            assert all(float(r["cold_minus_warm"]) == 0 for r in paired)
    # Five adjacent blocks exactly partition the 100k measurement window.
    for r in windows:
        if r["measured"] != "100000":
            continue
        sliced = [float(b["race_mean"]) for b in blocks if b["seed"] == r["seed"] and b["rho"] == r["rho"]]
        assert len(sliced) == 5 and math.isclose(fmean(sliced), float(r["race_mean"]))


def quadrature():
    # Independent midpoint integration over the mixing law. Recover the mixing weight
    # from integrated cross-moments; this check never imports the analytical formula.
    n = 200000
    x2 = xb = first = second = 0.0
    for i in range(n):
        u = (i + .5) / n
        x, b = -math.log(u), -math.log1p(-u)
        v = min(x, b)
        x2 += x*x
        xb += x*b
        first += v
        second += v*v
    x2, xb = x2/n, xb/n
    weight = (1-xb)/(x2-xb)
    return weight, weight+(1-weight)*first/n, weight*x2+(1-weight)*second/n


def check_dependence(path):
    weight, m1, m2 = quadrature()
    assert abs(weight - .392073) < .0001
    rows = read(path / "dependence-by-seed.csv")
    grid = read(path / "dependence-summary.csv")
    differences = read(path / "dependence-paired.csv")
    assert (len(rows), len(grid), len(differences)) == (48, 4, 8)
    for r in grid:
        rho = float(r["rho"])
        moment, moment2 = (m1, m2) if r["family"] == "matched_mixture" else (.5, .5)
        load = 2*rho*moment
        assert abs(float(r["race_load_theory"]) - load) < .0001
        assert abs(float(r["mean_min"]) - moment) < .004
        assert abs(float(r["mean_min_squared"]) - moment2) < .008
        assert abs(float(r["pearson"])) < .01
        for copy in ("primary", "secondary"):
            assert abs(float(r[copy+"_mean"]) - 1) < .01
            assert abs(float(r[copy+"_variance"]) - 1) < .02
            assert abs(float(r[copy+"_p95"]) + math.log(.05)) < .04
        if load < 1:
            exact = moment + rho*moment2/(1-load)
            assert abs(float(r["race_mean_theory"]) - exact) < .001
            assert abs(float(r["race_mean"])/exact - 1) < .03
        else:
            assert all(r[c] == "" for c in ("race_mean", "race_p95", "delta_mean", "race_mean_theory"))
    for d in differences:
        selected = [r for r in rows if r["rho"] == d["rho"]]
        samples = []
        for seed in range(1001, 1013):
            pair = {r["family"]: r for r in selected if int(r["seed"]) == seed}
            a, b = pair["independent"], pair["matched_mixture"]
            assert a["base_mean"] == b["base_mean"] and a["primary_mean"] == b["primary_mean"]
            metric = d["metric"]
            if b[metric]:
                samples.append(float(b[metric]) - float(a[metric]))
        if samples:
            m = fmean(samples)
            hw = 2.200985160082949 * stdev(samples) / math.sqrt(12)
            assert math.isclose(m, float(d["mix_minus_independent"]))
            assert math.isclose(m-hw, float(d["lo95"]))
            assert math.isclose(m+hw, float(d["hi95"]))
        else:
            assert d["mix_minus_independent"] == d["lo95"] == d["hi95"] == ""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    base = Path(__file__).resolve().parent / "evidence"
    parser.add_argument("--v2", type=Path, default=base/"v2")
    parser.add_argument("--v3", type=Path, default=base/"v3")
    args = parser.parse_args()
    check_windows(args.v2)
    check_dependence(args.v3)
    print("Checked 22 window/block diagnostics, 48 dependence runs, 8 paired contrasts and two numerical moments.")
