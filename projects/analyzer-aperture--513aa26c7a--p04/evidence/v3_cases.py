"""Reproduce both reviewer challenges through the actual CLI and print a compact report."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.check_output([sys.executable, "-B", ROOT/"analyzer.py", *map(str, args)], text=True)


def fit(folder, angles, readings, sigma):
    path = folder/"readings.csv"
    with path.open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["angle_deg", "intensity"])
        writer.writerows(zip(angles, readings))
    return json.loads(run("fit", path, "--sigma", sigma))


with TemporaryDirectory() as temp:
    folder = Path(temp)
    angles = [0, 45, 90, 135]
    phi = np.deg2rad(2*np.array([0, 5, 10, 15]))
    a = np.column_stack([np.ones(4), np.cos(phi), np.sin(phi)]) / 2
    eig, vec = np.linalg.eigh(np.linalg.inv(a.T @ a)[1:, 1:])
    short_axis_qu = 4*np.sqrt(eig[0])*vec[:, 0]
    cases = {
        "perfect": fit(folder, angles, [40,25,10,25], 1),
        "40sigma_residual": json.loads(run("fit", ROOT/"reviews/repro-misfit.csv", "--sigma", 1)),
        "narrow_short_axis": fit(folder, [0,5,10,15], a @ [100,*short_axis_qu], 1),
        "true_unpolarized": fit(folder, angles, [25]*4, 1),
        "exact_zero": fit(folder, angles, [25]*4, 0),
        "exact_inconsistent": fit(folder, angles, [60,5,30,5], 0),
        "rank_one": fit(folder, [0]*4, [20,20,20,28], 1)
    }
    dest = folder/"null-study"
    run("study", dest, "--degree", 0, "--trials", 12000, "--seed", 813, "--sigma", 2,
        "--axes", -1, "--angles-a", 12,57,102,147, "--angles-b", 12,17,22,27)
    plans = json.loads((dest/"report.json").read_text())["cases"][0]["plans"]
    null_rates = {name: {k: plan["statistics"][k] for k in
                        ["ellipse_nonzero_count","ellipse_nonzero_fraction","axis_resolved_count",
                         "axis_resolved_fraction","axis_mae_resolved_deg"]} for name, plan in plans.items()}
    print(json.dumps(dict(fits=cases, null_study=null_rates), indent=2, allow_nan=False))
