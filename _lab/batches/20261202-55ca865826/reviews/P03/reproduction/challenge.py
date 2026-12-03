"""Run against an extracted P03 V1 directory. Output evaluation JSON on stdout."""
import csv
from fractions import Fraction
import json
from math import comb
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

root = Path(sys.argv[1]).resolve()
def plan(n, p, g):
    cp = subprocess.run([sys.executable,"wilks.py","plan","--batches",str(n),"--content",p,
                         "--confidence",g],cwd=root,capture_output=True,text=True,check=True)
    exact = [sum((comb(n,j)*Fraction(p)**j*(1-Fraction(p))**(n-j)
                  for j in range(r)), Fraction(0)) for r in range(1,n+1)]
    return dict(cli=json.loads(cp.stdout),exact_cdfs=list(map(str,exact)),
                tight_rank=next((r for r,v in enumerate(exact,1) if v>=Fraction(g)),None))
plans=[plan(3,".2",g) for g in (".8959999999999999",".896",".8960000000000001")]
plans.append(plan(3,".1",".7290000000000001"))
with TemporaryDirectory() as folder:
    out=Path(folder)
    f=out/"readings.csv"
    f.write_text("batch,position,reading\nb1,A,1\nb2,A,2\nb3,A,100\n")
    cp=subprocess.run([sys.executable,"wilks.py","audit",f,"--position","A","--target","latent",
                       "--rounding","none","--content",".2","--confidence",".896"],cwd=root,
                      text=True,capture_output=True,check=True)
    audit=json.loads(cp.stdout)
    cp=subprocess.run([sys.executable,"study.py","--out",out,"--design","60x3",
                       "--rho",".5000001",".5000002","--trials","17"],
                      cwd=root,capture_output=True,text=True,check=True)
    with np.load(out/"trial_orders.npz") as npz:
        keys=list(npz)
    with (out/"rates.csv").open() as f:
        labels=sorted({(r["rho"],r["cell"]) for r in csv.DictReader(f)})
print(json.dumps(dict(plans=plans,audit=audit,expected_audit_limit=2,
                      custom_study_stdout=cp.stdout,rho_cell_labels=labels,npz_keys=keys),indent=2))
