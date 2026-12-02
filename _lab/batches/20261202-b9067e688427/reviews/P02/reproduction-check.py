"""Run from a fresh copy of the project; no study functions are imported."""
import csv
import json
import subprocess
import sys
from fractions import Fraction as F
from functools import cache
from math import comb


@cache
def get_p(d, b):
    counts = [comb(d, i) for i in range(d+1)]
    atom = counts[b]
    equally_extreme = sum(x for x in counts if x == atom)
    more_extreme = sum(x for x in counts if x < atom)
    exact = F(more_extreme + equally_extreme, 2**d)
    # Implements the project's stated central-cell convention.
    mid = F(1) if 2*b == d else F(2*more_extreme + equally_extreme, 2**(d+1))
    return exact, mid


with open("demo/grid.csv") as f:
    rows = list(csv.DictReader(f))
for row in rows:
    d, a, q = int(row["d"]), F(row["alpha"]), F(row["q"])
    for method, name in enumerate(("exact", "mid")):
        rejection = [b for b in range(d+1) if get_p(d,b)[method] <= a]
        total = sum(comb(d,b) * q**b * (1-q)**(d-b) for b in rejection)
        assert total == F(row[name + "_fraction"])
print("independent equal-null atom ordering matches", len(rows), "grid rows")
for args in [
    ["sweep", "--d-min", "1", "--d-max", "1", "--q", "1/2", "--alpha", "1/2"],
    ["sweep", "--d-min", "256", "--d-max", "256", "--q", "0.1234567890123456789"],
]:
    p = subprocess.run([sys.executable, "mcnemar.py", *args], capture_output=True, text=True)
    print(" ".join(args), "exit", p.returncode)
    if p.returncode:
        print(p.stderr.strip().splitlines()[-1])
    else:
        row = json.loads(p.stdout)
        print("exact/mid decisions", row["exact"]["accept_b"], row["mid"]["accept_b"])
        if args[-1] == "1/2":
            assert row["exact"]["fraction"] == "0" and row["mid"]["fraction"] == "1"
print("d=1, null p pairs for the only two outcomes:", [tuple(map(str,get_p(1,b))) for b in (0,1)])
