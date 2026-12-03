"""Deterministic standalone replay timing (Python standard library)."""
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from smith import solve
from verify import verify

m, n = 14, 20
a = [[int(i==j)*2 + int(j==i+1)*4 + int(j==i+5)*6 for j in range(n)] for i in range(m)]
p = {"A": a, "b": [sum(row) for row in a]}
cert = solve(a,p["b"])
times = []
for _ in range(7):
    start = perf_counter()
    assert verify(p,cert)
    times.append(perf_counter()-start)
print(json.dumps({"shape":[m,n],"steps":len(cert["steps"]),"rank":cert["rank"],
                  "repeats":7,"median_seconds":round(median(times),6),
                  "all_seconds":[round(t,6) for t in times]}))
