"""Independently verify P04 V4. Optional argument is an extracted project directory."""
import csv
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.stats import t as student_t

root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
evidence = root / "evidence"
intervals = {"mean_low", "mean_high"}
tables = ("grid_cost.csv", "pair_cost.csv")


def read_rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


with TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, "decisions.py", "report", "--archive", "evidence/v1",
                    "--out", tmp], cwd=root, check=True)
    for name in tables:
        assert (Path(tmp) / name).read_bytes() == (evidence / "v4" / name).read_bytes()
    with np.load(Path(tmp) / "grid_cost.npz") as regenerated, np.load(evidence / "v4/grid_cost.npz") as saved:
        for field in saved.files:
            np.testing.assert_array_equal(saved[field], regenerated[field])

for name in tables:
    old = read_rows(evidence / "v3" / name)
    new = read_rows(evidence / "v4" / name)
    total = affected = removed = untouched = 0
    for a, b in zip(old, new, strict=True):
        total += 1
        if b["law"] == "t6" and b["cost"].startswith("matrix_"):
            assert all(b[k] == "" for k in intervals)
            assert all(a[k] == b[k] for k in a.keys() - intervals)
            affected += 1
            removed += bool(a["mean_low"])
        else:
            assert a == b
            untouched += 1
    print(name, "rows", total, "t6 matrix rows", affected, "intervals newly blank", removed,
          "other rows identical", untouched)

with np.load(evidence/"v3/grid_cost.npz") as old, np.load(evidence/"v4/grid_cost.npz") as new:
    assert set(old.files) == set(new.files)
    for key in old.files:
        np.testing.assert_array_equal(old[key], new[key])
    print("unchanged raw arrays", sorted(old.files))

# Reconstruct the two cited cells directly from saved population-loss curves.
import json
m = json.loads((evidence/"v1/manifest.json").read_text())
def cell_idx(law, spec, p, n):
    return next(i for i, c in enumerate(m["cells"]) if
                (c["law"], c["spectrum"], c["p"], c["n"]) == (law, spec, p, n))
with np.load(evidence/"v1/raw.npz") as z:
    idx = cell_idx("t6", "sphere", 16, 8)
    f, s = z["grid_fro"][idx], z["grid_score"][idx]
    cost = f[np.arange(len(s)), s.argmin(axis=1)] - f.min(axis=1)
    idx = cell_idx("gaussian", "spike", 16, 21)
    dF = z["fro"][idx, :, 3] - z["fro"][idx, :, 4]
    dS = z["score"][idx, :, 3] - z["score"][idx, :, 4]
    flip_cost = abs(dS[dF*dS < 0])
print("t6 matrix mean, median, q90, positive count", cost.mean(), np.median(cost),
      np.sort(cost)[89], np.count_nonzero(cost))
assert np.isclose(cost.mean(), .4041450663042309) and np.median(cost) == np.sort(cost)[89] == 0.
half = student_t.ppf(.975, len(flip_cost)-1)*np.std(flip_cost, ddof=1)/math.sqrt(len(flip_cost))
bounds = flip_cost.mean()-half, flip_cost.mean()+half
print("Gaussian flips/100, mean/interval", len(flip_cost), flip_cost.mean(), bounds)
row = next(r for r in read_rows(evidence/"v4/pair_cost.csv") if
           (r["law"], r["spectrum"], r["p"], r["n"], r["a"], r["b"], r["cost"], r["subset"])
           == ("gaussian","spike","16","21","OAS","CV","score_at_matrix_winner","flips_only"))
np.testing.assert_allclose([float(row["mean_low"]),float(row["mean_high"])], bounds, atol=1e-14)
assert len(flip_cost) == 71

# Independent perturbation of a new, seeded, 8x16 heavy-tailed training matrix.
# Use positive-eigenvalue formulas with a structural zero-alpha singularity.
rng = np.random.default_rng(841934)
base = rng.normal(size=(8, 16)) * np.sqrt(4/rng.chisquare(6, size=(8, 1)))
grid = np.linspace(0, 1, 21)
coeff = (1-.05)**2 * ((base[0] @ base[0])/8)**2 * (1-1/16)/16
for radius in (30, 300, 3000):
    x = base.copy()
    x[0] *= radius
    eig = np.maximum(0, np.linalg.eigvalsh(x.T@x/8))
    vals = (1-grid[:,None])*eig + grid[:,None]*eig.mean()
    fro = ((vals-1)**2).mean(axis=1)
    predictive = np.r_[np.inf, (np.log(vals[1:])+1/vals[1:]-1).mean(axis=1)/2]
    ifro, ipred = int(np.argmin(fro)), int(np.argmin(predictive))
    assert (ifro, ipred) == (20, 1)
    normalized = (fro[ipred]-fro[ifro])/radius**4
    print("radial multiplier, alphas, cost/R^4", radius, grid[ifro], grid[ipred], normalized)
np.testing.assert_allclose(normalized, coeff, rtol=1e-5)
print("analytical limiting coefficient", coeff)
print("all independent comparisons passed")
