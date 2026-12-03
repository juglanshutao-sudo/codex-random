"""Check delivered artifacts from the perspective of a reader with only their CSVs."""
import csv
import gzip
import math
import sys
from collections import defaultdict
from itertools import groupby
from pathlib import Path

folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo/study")
groups = defaultdict(list)
with (folder/"replicates.csv").open() as f:
    for r in csv.DictReader(f):
        groups[int(r["cell"]),int(r["rep"])].append(r)
seen = set()
count = 0
with gzip.open(folder/"trials.csv.gz","rt") as f:
    for k,items in groupby(csv.DictReader(f),key=lambda r:(int(r["cell"]),int(r["rep"]))):
        rows=list(items)
        seen.add(k)
        count+=len(rows)
        nturn=0
        direction=0
        for i,r in enumerate(rows):
            if i+1 < len(rows):
                diff=float(rows[i+1]["level"])-float(r["level"])
                move=int(diff>0)-int(diff<0)
            else:
                move=0
            rev=bool(move and direction and move!=direction)
            assert (move,int(rev))==(int(r["move"]),int(r["reversal"]))
            direction=move or direction
            nturn+=rev
        for est in groups[k]:
            assert len(rows)==int(est["trials"]) and nturn==int(est["reversals"])
assert seen == groups.keys()
print(f"{count} real presentations, {len(seen)} staircases; every move and reversal reconstructed independently from adjacent levels")
for s in csv.DictReader((folder/"summary.csv").open()):
    v=[r for (c,_), records in groups.items() if c==int(s["cell"])
       for r in records if r["fit_multiplier"]==s["fit_multiplier"] and r["reversal_est"] and r["mle_est"]]
    assert len(v)==int(s["paired"])
    for k,field in [("rev","reversal_est"),("mle","mle_est")]:
        if v:
            rmse=math.sqrt(sum((float(r[field])-float(s["threshold"]))**2 for r in v)/len(v))
            assert math.isclose(rmse,float(s[k+"_rmse"]),abs_tol=1e-12)
print("paired denominators and both RMSEs match saved summary rows")
