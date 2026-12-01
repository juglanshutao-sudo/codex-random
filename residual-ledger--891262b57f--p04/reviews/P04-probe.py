"""Run from the P04 directory. Reclassify every budget pair and one false endpoint."""
import csv
import gzip
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from experiment import build_system, solve

with gzip.open("verification/full-traces.csv.gz","rt") as f:
    events = Counter(r["event"] for r in csv.DictReader(f))
print("events",events)
for cap in (64,128,256,500,1000):
    pairs = defaultdict(dict)
    sample = None
    with open(f"sensitivity/cap-{cap}/runs.csv") as f:
        for row in csv.DictReader(f):
            key = tuple(int(row[k]) for k in ("grid","spread","seed"))
            arm = row["arm"]
            y = float(row["true_rel"]) <= 1e-5
            assert y == bool(int(row["success"])) and int(row["products"]) <= cap
            pairs[key][arm] = y
            if sample is None and arm == "early10" and int(row["false_success"]):
                sample = key
    counts = Counter((p["early10"],p["late1"]) for p in pairs.values())
    print(cap, dict(counts))
    if cap == 1000 and sample is not None:
        grid,spread,seed = sample
        d,b,A = build_system(*sample)
        for arm in ("early10","late1"):
            x, _ = solve(A,d,b,arm,1e-5,cap)
            u = d.ravel()*x.astype(float)
            errors = []
            for i in range(len(b)):
                y,j = divmod(i,grid)
                neighbors = [(y+v)*grid+j+h for v,h in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=y+v<grid and 0<=j+h<grid]
                errors.append(math.fsum([b[i],-4*d.flat[i]*u[i],*[d.flat[i]*u[k] for k in neighbors]]))
            print("rechecked",sample,arm,math.sqrt(math.fsum(v*v for v in errors))/grid)
