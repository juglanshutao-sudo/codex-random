"""Independent CLI controls, run from project root with Python 3.11+."""
import csv
import itertools
import json
import math
import statistics as st
import subprocess
import sys
import tempfile
from pathlib import Path

def examine(rows, factors=None):
    with tempfile.TemporaryDirectory() as d:
        source = Path(d)/"input.csv"
        with source.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(("sample","a","b","c","d"))
            for i, row in enumerate(rows):
                writer.writerow((i,*row))
        cmd = [sys.executable,"closure.py",str(source),"--pair","a","b","--keep","a","b","c"]
        if factors:
            cmd += ["--scales",*map(str,factors)]
        result = json.loads(subprocess.check_output(cmd))
        return [(v["pearson"]["value"],v["vlr"]) for v in result["views"]]

def corr(rows, cols):
    points = [(row[0]/sum(row[:cols]),row[1]/sum(row[:cols])) for row in rows]
    return st.correlation(*zip(*points))

soil=[(1,2,1,6),(2,1,1,6),(3,3,2,2)]
print("Aitchison p4-5 scaled soil",examine(soil))
paired=[(2,5,3),(3,3,4),(4,2,4)]*2
grid=[]
for k in range(2,161):
    rows=[(*r,2 if i<3 else k) for i,r in enumerate(paired)]
    grid.append((k,corr(rows,4),corr(rows,3)))
print("grid first positive/strong/count",next(k for k,f,g in grid if f>0), next(k for k,f,g in grid if f>=.5 and g<=-.5),sum(f>=.5 and g<=-.5 for k,f,g in grid))
for k in [2,49,50,160]:
    print("threshold",grid[k-2])
print("six identical rents of 160",examine([(*r,160) for r in paired]))
permuted=[]
for ix in itertools.combinations(range(6),3):
    rows=[(*r,160 if i in ix else 2) for i,r in enumerate(paired)]
    permuted.append((corr(rows,4),ix))
print("20 rent assignments (all 3 high), range; strong count",min(permuted),max(permuted),sum(r>=.5 for r,ix in permuted))
rows=[(*r,2 if i<3 else 160) for i,r in enumerate(paired)]
groups=[[(r[0]/sum(r),r[1]/sum(r)) for r in rows[i:i+3]] for i in (0,3)]
cov=lambda x,y: st.covariance(x,y)*(len(x)-1)/len(x)
within=st.mean(cov(*zip(*g)) for g in groups)
means=[tuple(map(st.mean,zip(*g))) for g in groups]
between=cov(*zip(*means))
allcov=cov(*zip(*(groups[0]+groups[1])))
print("population covariance within, between, total",within,between,allcov)
assert math.isclose(within+between,allcov)
