"""Run from the project root; an optional empty work directory keeps SVG outputs for inspection."""
import csv
import itertools
import json
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

p=Path.cwd()
with TemporaryDirectory() as tmp:
    work=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tmp)
    work.mkdir(parents=True,exist_ok=True)
    def export(name,path,*args):
        dest=work/name
        subprocess.check_output([sys.executable,"-B",p/"run.py",path,*args,"--out",dest])
        data=json.loads((dest/"summary.json").read_text())
        with (dest/"bins.csv").open() as f: bins=list(csv.DictReader(f))
        masses=[int(b["n"]) for b in bins]
        counts=sum(Fraction(b["cancelled"])>0 for b in bins)
        print(name,"n",masses,"ECE",data["scores"]["coarse"],"cancelled",data["scores"]["cancelled"],
              "Brier",data["scores"]["brier"],"nonzero boxes",counts)
        return masses,data
    for name in ("calibrated","multiple-cancellations"):
        args=["--edges","0,1" if name=="calibrated" else "0,1/2,1"]
        export(name,p/f"examples/{name}.csv",*args)
    for rule,sizes in (("crossing",[99,1]),("nearest",[49,51])):
        masses,data=export(rule,p/"examples/rank-signed.csv","--quantiles","2","--quantile-rule",rule)
        assert masses==sizes and Fraction(data["scores"]["brier"])==Fraction(9,40)
    custom=work/"tied.csv"
    custom.write_text("p,n,events\n0,3,1\n1/2,2,1\n1,3,2\n")
    for k in (2,3,7):
        masses,data=export("k"+str(k),custom,"--quantiles",str(k),"--quantile-rule","nearest")
        print("balance",data["quantile_balance"])
        expected={2:[3,5],3:[3,2,3],7:[3,2,3]}[k]
        assert masses==expected
        assert data["quantile_balance"]["missing_bins"]==max(0,k-3)
    masses,data=export("nonoptimal",p/"examples/three-bin-limit.csv","--quantiles","3","--quantile-rule","nearest")
    group=[1,1,2,3,2]
    options=[]
    for a,b in itertools.combinations(range(1,len(group)),2):
        counts=[sum(group[:a]),sum(group[a:b]),sum(group[b:])]
        options.append((max(abs(n-3) for n in counts),counts))
    print("greedy loss",max(abs(n-3) for n in masses),"enumerated best",min(options))
    assert min(options)[0]==1<max(abs(n-3) for n in masses)
