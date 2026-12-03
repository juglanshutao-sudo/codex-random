"""Independent reconstruction from archived presentations and public CLI."""
import csv
import gzip
import io
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.special import expit


def run(*args):
    return subprocess.run([sys.executable,*map(str,args)],capture_output=True,check=True,text=True).stdout


primary = [row for row in csv.DictReader(open("demo/study/replicates.csv"))
           if (row["threshold"],row["trials"],row["step"],row["fit_multiplier"]) == ("7.5","40","1","1")]
cell = primary[0]["cell"]
levels, outcomes, rev = [], [], []
with gzip.open("demo/study/trials.csv.gz","rt") as source:
    relevant = (row for row in csv.DictReader(source) if row["cell"] == cell)
    for i, group in itertools.groupby(relevant,key=lambda r:int(r["rep"])):
        trace = list(group)
        x = np.array([float(r["level"]) for r in trace])
        y = np.array([int(r["correct"]) for r in trace])
        changed = np.flatnonzero(np.diff(x))
        directions = np.sign(np.diff(x)[changed])
        turns = x[changed[1:][np.diff(directions)!=0]]
        value = turns[2:].mean()
        assert abs(value-float(primary[i]["reversal_est"]))<1e-12
        levels.append(x)
        outcomes.append(y)
        rev.append(value)
assert len(rev) == 300
q = 1/math.sqrt(2)
b = math.log((q-.5)/(.98-q))
published = list(csv.DictReader(open("evidence/v3/search-window.csv")))
live = list(csv.DictReader(io.StringIO(run("fit_window.py","--repeats",300))))
assert published == live
for lo,hi,row in [(0,8,live[0]),(-2,10,live[1]),(-4,12,live[2])]:
    grid = np.arange(lo*100,hi*100+1) / 100
    values = []
    for x,y in zip(levels,outcomes):
        p = .5 + .48 * expit(.9*(x[:,None]-grid)+b)
        ll = np.where(y[:,None],np.log(p),np.log1p(-p)).sum(axis=0)
        assert np.sum(ll == np.max(ll)) == 1
        values.append(grid[np.argmax(ll)])
    values = np.array(values)
    rmse = np.mean((values-7.5)**2)**.5
    assert row["resolved"]=="300" and int(row["upper"])==sum(values==hi)
    assert abs(rmse-float(row["rmse"]))<1e-12
    print("raw 300 paired tracks", lo,hi,sum(values==hi),rmse)
    if lo == 0:
        rmse_delta = rmse - np.mean((np.array(rev)-7.5)**2)**.5
        print("paired primary RMSE difference", rmse_delta)

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    config = json.load(open("study.json"))
    config.update(thresholds=[7.5],budgets=[40],steps=[1],fit_multipliers=[1],repetitions=4,bootstrap=10)
    src = folder/"input.json"
    src.write_text(json.dumps(config))
    unrelated = folder/"reader.png"
    unrelated.write_bytes(b"reader content")
    for mode,opts,name in [("trace",["--seed","11"],"trajectory.png"),("study",["--config",src],"errors.png")]:
        run("lab.py",mode,*opts,"--out",folder)
        assert (folder/name).exists()
        if mode == "trace":
            opts = ["--seed","12"]
        else:
            config["seed"] += 1
            src.write_text(json.dumps(config))
        run("lab.py",mode,*opts,"--out",folder,"--no-plot")
        assert not (folder/name).exists() and unrelated.read_bytes() == b"reader content"
        print("same-folder no-plot", mode, "current data only, unrelated image preserved")
    weak = json.loads(run("lab.py","trace","--seed",17,"--trials",1,"--slope","1e-12","--no-plot","--out",folder))
    assert (weak["mle_est"],weak["mle_status"]) == (0.,"lower")
    print("weak finite monotone slope", weak["mle_est"],weak["mle_status"])
