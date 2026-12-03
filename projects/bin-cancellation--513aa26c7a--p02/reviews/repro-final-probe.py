"""Run from the frozen project's root. Reads only inputs, writes to a temporary directory."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def cli(*args):
    return subprocess.check_output([sys.executable, "-B", *map(str, args)], text=True).strip()

def load(path):
    return json.loads(path.read_text())

with tempfile.TemporaryDirectory() as scratch:
    work=Path(scratch)
    src=work/"tied.csv"
    src.write_text("p,n,events\n0,4,1\n1/2,1,0\n0.50,1,1\n1,4,3\n")
    for rule, k in [("nearest",2),("crossing",2),("nearest",7),("nearest",1)]:
        dest=work/f"{rule}{k}"
        print(cli("run.py",src,"--quantiles",k,"--quantile-rule",rule,"--out",dest))
        s=load(dest/"summary.json")
        rows=list(csv.DictReader((dest/"bins.csv").open()))
        counts=[int(r["n"]) for r in rows]
        print(rule,k,counts,s["quantile_balance"],s["scores"])
        assert counts=={("nearest",2):[4,6],("crossing",2):[6,4],("nearest",7):[4,2,4],("nearest",1):[10]}[(rule,k)]
    print("V1",cli("run.py","reviews/repro-calibrated.csv","--edges","0,1/4,1/2,3/4,9/10,1","--reps",19,"--seed",713,"--out",work/"zero"))
    scores=load(work/"zero"/"summary.json")["scores"]
    assert scores["cancelled"]=="0" and scores["brier"]=="13/96"
