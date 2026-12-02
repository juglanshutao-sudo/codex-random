"""Audit rebuilt budget files and exactly score a solver counterexample."""
import csv
import gzip
import json
import sys
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from experiment import build_system, solve

def ledger(path):
    with path.open() as f:
        return [{k:v for k,v in r.items() if not k.endswith("_seconds")} for r in csv.DictReader(f)]
root = Path("rerun-budgets")
for cap in (64,128,256,500,1000):
    key=f"cap-{cap}"
    rows = ledger(root/key/"runs.csv")
    assert rows == ledger(Path("sensitivity")/key/"runs.csv")
    groups=defaultdict(dict)
    for r in rows:
        assert 32<=int(r["seed"])<=63 and int(r["products"])<=cap
        groups[(r["grid"],r["spread"],r["seed"])][r["arm"]]=int(r["success"])
    assert len(groups)==256
    early=sum(p["early10"]>p["late1"] for p in groups.values())
    late=sum(p["early10"]<p["late1"] for p in groups.values())
    print("cap",cap,"early-only",early,"late-only",late,"pp",(early-late)*100/len(groups))
for name in ("budgets.csv","extremes.json"):
    assert (root/name).read_bytes()==(Path("sensitivity")/name).read_bytes()
assert Path("rerun-all/traces.csv.gz").read_bytes()==Path("verification/full-traces.csv.gz").read_bytes()
assert ledger(Path("rerun-all/runs.csv"))==ledger(Path("evidence/runs.csv"))
# Exact dyadic residual from the four neighbors of each node, independent of both solver products and the supplied stencil.
case_list=[(2,0,cap,"late1") for cap in (286,287,288)]
case_list.extend((3,34,cap,arm) for cap,arm in [(500,"late1"),(1000,"late1"),(1000,"early10")])
for spread,seed,cap,arm in case_list:
    d,b,M=build_system(16,spread,seed)
    x,r=solve(M,d,b,arm,1e-5,cap)
    n=len(d); scaled=[Fraction(float(v))*Fraction(float(w)) for v,w in zip(d.flat,x)]
    residuals=[]
    for i,q in enumerate(scaled):
        a,j=divmod(i,n)
        near=[scaled[aa*n+jj] for aa,jj in ((a-1,j),(a+1,j),(a,j-1),(a,j+1)) if 0<=aa<n and 0<=jj<n]
        residuals.append(Fraction(int(b[i]))-Fraction(float(d.flat[i]))*(4*q-sum(near)))
    squared=sum(t*t for t in residuals)/sum(int(v)**2 for v in b)
    assert r['success']==int(squared<=Fraction(1,10**10))
    print('spread/seed/cap/arm',spread,seed,cap,arm,r['stop'],r['products'],float(squared)**.5)
