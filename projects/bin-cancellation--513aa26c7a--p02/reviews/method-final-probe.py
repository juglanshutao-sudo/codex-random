"""Run from frozen project root; optional argv[1] retains one generated SVG."""
import csv
from fractions import Fraction as F
from itertools import combinations
import json
from pathlib import Path
from random import Random
import shutil
import subprocess
import sys
import tempfile

rng = Random(10419)
with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    for case in range(32):
        n = [49,50,1] if case == 0 else [rng.randrange(1,12) for i in range(rng.randrange(1,8))]
        k = 2 if case == 0 else rng.randrange(1,9)
        ps = [F(i,max(1,len(n)-1)) for i in range(len(n))]
        events = [rng.randrange(v+1) for v in n]
        path = root / "table.csv"
        with path.open("w") as f:
            w = csv.writer(f)
            w.writerow(["p","n","events"])
            w.writerows(zip(ps,n,events))
        brier = sum(e*(1-p)**2+(w-e)*p*p for p,w,e in zip(ps,n,events))/sum(n)
        possibilities = list(combinations(range(1,len(n)),k-1))
        equal_possible = any(all(sum(n[a:b])*k == sum(n) for a,b in
                                 zip((0,*cuts),(*cuts,len(n)))) for cuts in possibilities)
        pair = []
        for rule in ("crossing","nearest"):
            dest = root / f"{case}-{rule}"
            subprocess.run([sys.executable,"-B","run.py",str(path),"--quantiles",str(k),
                            "--quantile-rule",rule,"--out",str(dest)],check=True,stdout=subprocess.DEVNULL)
            rows = list(csv.DictReader((dest/"bins.csv").open()))
            s = json.loads((dest/"summary.json").read_text())
            masses = [int(b["n"]) for b in rows]
            balance = s["quantile_balance"]
            assert balance["equal_counts_possible"]==equal_possible
            assert balance["missing_bins"] == k-len(masses)
            gaps = [F(m)-F(sum(n),k) for m in masses+[0]*(k-len(masses))]
            assert max(map(abs,gaps)) == F(balance["max_abs_count_gap"])
            assert sum(masses)==sum(n) and F(s["scores"]["brier"])==brier
            if rule=="nearest":
                assert len(masses)==min(k,len(n))
            pair.append((rule,masses,str(s["scores"]["cancelled"])))
            if case == 0 and rule == "nearest" and len(sys.argv)>1:
                shutil.copyfile(dest/"reliability.svg",sys.argv[1])
        if case == 0:
            print("independent signed case",n,events,pair,"Brier",brier)
    print("validated 64 CLI reports including exhaustive exact-equal feasibility")
