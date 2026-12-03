"""Run in the reviewed project directory: python3 -B reviews/method-probe.py"""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np


def invoke(*args):
    return subprocess.check_output([sys.executable, "-B", "analyzer.py", *map(str,args)], text=True)


with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    target = root / "study"
    print(invoke("study", target, "--axes", "17", "--seed", "7", "--trials", "1000", "--sigma", "2"))
    study = json.loads((target / "report.json").read_text())
    for k, v in study["designs"].items():
        theta = np.deg2rad(v["angles_deg"])
        A = np.array([np.ones(4), np.cos(2*theta), np.sin(2*theta)]).T/2
        covariance = 4 * np.linalg.inv(A.T @ A)
        assert np.allclose(v["covariance_stokes"], covariance)
        stats = study["cases"][0]["plans"][k]["statistics"]
        print("design", k, "theory", np.trace(covariance[1:, 1:])/2,
              "simulation", stats["linear_mse"])
    angles = [0,60,90,150]
    path = root / "axis.csv"
    def fit(angles, readings, sigma):
        with path.open("w") as f:
            w = csv.writer(f)
            w.writerow(["angle_deg", "intensity"])
            w.writerows(zip(angles, readings))
        return json.loads(invoke("fit", path, "--sigma", sigma))
    r = fit(angles, [70,40,30,60], 0)
    print("exact 0-degree axis", r["stokes"], r["axis_deg"], r["axis_status"])
    angles = [0,5,10,15]
    phase = 2*np.deg2rad(angles)
    A = np.array([np.ones(4), np.cos(phase), np.sin(phase)]).T/2
    cov = np.linalg.inv(A.T@A)[1:,1:]
    ev, vec = np.linalg.eigh(cov)
    qu = 4*np.sqrt(ev[0])*vec[:,0]
    r = fit(angles, A@np.array([100,*qu]), 1)
    print("narrow-direction challenge", qu, "D2", qu@np.linalg.solve(cov,qu),
          "disk radius", np.sqrt(ev[-1]*5.991465), r["axis_status"])
