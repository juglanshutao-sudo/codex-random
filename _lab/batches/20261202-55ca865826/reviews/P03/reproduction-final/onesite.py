"""At the bias boundary, check maximum-order probabilities and shared selections."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
root=Path(sys.argv[1]).resolve()
with TemporaryDirectory() as tmp:
    d=Path(tmp)
    args=["stress.py","--out",d,"--batches","60","--repeats","1","--rho",".37",
          "--bias",".5","--seed","8573","--trials","5000"]
    cp=subprocess.run([sys.executable,*args],cwd=root,capture_output=True,text=True,check=True)
    with np.load(d/"orders.npz") as arr: orders=arr["orders"]
    with (d/"rates.csv").open() as f: rates=list(csv.DictReader(f))
q_physical=.95
q_device=1.4
def F(x):return min(1,max(0,x))
def succ(t):return 1-F(t)**60
def shared(q): return (succ(q-.5)+succ(q+.5))/2
refs=[succ(.95)]*4+[shared(q_device),shared(q_physical),shared(q_physical-.5)]
delta=[float(r["analytic"])-v for r,v in zip(rates,refs)]
assert np.array_equal(orders[:,0],orders[:,1]) and np.array_equal(orders[:,0],orders[:,2])
assert max(map(abs,delta))<1e-14
print(json.dumps(dict(command=list(map(str,args)),exact=refs,observed=[float(r["rate"]) for r in rates],
                      max_analytic_difference=max(map(abs,delta)),choices_equal_each_trial=True),indent=2))
