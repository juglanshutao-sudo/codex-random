"""Check pairing, unstable-cell masking, primary decisions, and simple analytical limits."""
import csv
import math
import sys
from pathlib import Path
from statistics import fmean

from experiment import LOADS, CORRELATIONS, SEEDS


def read(folder, name):
    with (folder / name).open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def check(folder):
    runs, grid = read(folder, "paired-runs.csv"), read(folder, "grid.csv")
    assert len(grid) == 16 and len(runs) == 192
    assert {(float(r["rho"]), float(r["corr"]), int(r["seed"])) for r in runs} == {
        (l, c, s) for l in LOADS for c in CORRELATIONS for s in SEEDS}
    for rho in LOADS:
        for seed in SEEDS:
            values = {r["base_mean"] for r in runs if float(r["rho"]) == rho and int(r["seed"]) == seed}
            assert len(values) == 1
    for r in grid:
        rho, corr = float(r["rho"]), float(r["corr"])
        assert abs(float(r["race_work"]) - (1 + corr)) < .025
        assert abs(float(r["base_mean"]) * (1 - rho ** 2) - 1) < .08
        assert abs(2 * float(r["unused_replica_work"]) - float(r["race_work"])) < 1e-12
        if rho * (1 + corr) >= 1:
            assert all(r[field] == "" for field in ("race_mean", "race_p95", "delta_mean", "delta_p95"))
        elif rho * (1 + corr) <= .85:
            assert abs(float(r["race_mean"])/float(r["race_mean_theory"]) - 1) < .09
        if corr == 0 and rho == .25:
            exact = -math.log(.05) / (2 * (1 - rho))
            assert abs(float(r["race_p95"]) / exact - 1) < .05
    for d in read(folder, "decisions.csv"):
        metric = d["metric"]
        values = [float(r["delta_" + metric]) for r in runs
                  if float(r["rho"]) == float(d["rho"]) and float(r["corr"]) == float(d["corr"])]
        assert math.isclose(fmean(values), float(d["mean_delta"]))
    print("Verified 192 seed cells, paired workloads, cost accounting, masks and analytical controls.")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "evidence/v1")
