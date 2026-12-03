"""Independent review C. Fit the three complex channel spectra to a linear model."""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np


def table(name):
    with Path("evidence",name+".csv").open() as f:
        return list(csv.DictReader(f))


def inspect(b,c):
    result = subprocess.run([sys.executable,"run.py","inspect","--angles",str(b),str(c),
                             "--order","2","--sigma","0"],capture_output=True,text=True,check=True)
    return json.loads(result.stdout)


def main():
    witness = table("null-witness")
    error = max(abs(float(row[f"{ch}_world1"])-float(row[f"{ch}_world2"])) for row in witness for ch in "ABC")
    assert len(witness)==256 and error < 1e-12
    print("Pointwise null witness",len(witness),error)
    rng = np.random.default_rng(73100)
    truth = rng.uniform(.25,1.1,11)*np.exp(1j*rng.uniform(-np.pi,np.pi,11))
    rows = table("raw-example")
    held = table("held-out")
    for name, bc in {"equal":(120,240),"near":(119,240),"offset":(110,245),"grid":(60,200)}.items():
        raw = np.array([[float(row[f"{ch}_um"]) for ch in "ABC"] for row in rows if row["layout"]==name])
        ph = np.deg2rad((0,*bc))
        channel = np.fft.rfft(raw, axis=0)*2/len(raw)
        axis = np.column_stack((np.cos(ph),np.sin(ph)))
        # The residual of the shape column after projecting onto the motion basis is |H|.
        error_terms = []
        for k in range(2,13):
            col = np.exp(1j*k*ph)
            gain = np.linalg.norm(col-axis@np.linalg.lstsq(axis,col,rcond=None)[0])
            if gain >= .08:
                design = np.column_stack((col,axis))
                estimate = np.linalg.solve(design,channel[k])[0]
                error_terms.append(abs(estimate-truth[k-2])**2)
        rms = np.sqrt(sum(error_terms)/2)
        entry = next(x for x in held if x["layout"]==name and x["seed"]=="73100"
                     and x["sigma_um"]=="0.06" and x["jitter_bound_deg"]=="0.3")
        assert abs(rms-float(entry["reported_subspace_rmse_um"])) < 1e-12
        print("Raw three-channel least squares",name,len(error_terms),round(rms,9))
    for turns in (0,10**8):
        row = inspect(120+360*turns,240+360*turns)
        print("Whole-turn invariance",turns,row["status"],row["gain"])


if __name__ == "__main__":
    main()
