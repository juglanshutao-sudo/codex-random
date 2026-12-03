"""Regression checks for failed enumeration gates and too-few variance batches."""
import csv
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def run(args):
    env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1")
    return subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,env=env,capture_output=True,text=True)


def check(condition, message):
    if not condition:
        raise ValueError(message)


with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    for name,expected,opts in (
        ("calibration-failure",2,["--seeds","2","--warm","8","--blocks","1024","--seed","3"]),
        ("minimum-length",0,["--temperatures","tc","--seeds","8","--warm","32","--blocks","512"])):
        study=root/name
        out=root/(name+"-report")
        sim=run(["experiment.py","run","--out",study,"--sizes","4",*opts])
        check(sim.returncode==0,sim.stderr)
        analysis=run(["analyze.py",study,"--out",out])
        check(analysis.returncode==expected,analysis.stderr)
        with (out/"ratios.csv").open() as f:
            ratios=list(csv.DictReader(f))
        check(all(int(r["batches_per_chain"])>=8 for r in ratios),"insufficient variance batches")
        check(all(math.isfinite(float(r[k])) for r in ratios for k in ("ratio","lower_95","upper_95")),"nonfinite interval")
        if expected:
            body=(out/"report.md").read_text()
            check(all(t in body for t in ("之外有 2 项","+11.96","-10.16")),"missing failed calibration rows")
        print(f"{name}: exit={expected}, {len(ratios)} finite interval rows, at least 8 complete batches")
