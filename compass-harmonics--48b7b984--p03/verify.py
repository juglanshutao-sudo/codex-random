"""Compare ordered sequences (complex steps) and binomial powers to the engine."""
import csv
import itertools
import json
import math
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys

from compass import critical, null_tails, observed, outcomes, powers, statistics


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def verify():
    counts = []
    steps = (1,1j,-1,-1j)
    for n in range(1,8):
        joint = Counter()
        for seq in itertools.product(steps, repeat=n):
            z = sum(seq)
            d = int(z.real*z.real + z.imag*z.imag)
            a = round(abs(sum(u*u for u in seq)))
            joint[d,a] += 1
        from_table = Counter()
        for table, d, a, m in outcomes(n):
            from_table[d,a] += m
            require(statistics(table[1:]+table[:1]) == (d,a), "quarter-turn")
        require(joint == from_table and sum(joint.values()) == 4**n, "joint frequency")
        dt, at = null_tails(n)
        for i, tail in enumerate((dt,at)):
            for t, p in tail.items():
                expected = F(sum(m for pair,m in joint.items() if pair[i] >= t), 4**n)
                require(p == expected, f"tail n={n} t={t}")
        counts.append({"n":n,"strings":4**n,"joint_cells":len(joint)})
    example = observed([4,0,4,0], F(1,20))
    require(example["axis"]["p"] == "1/128" and example["direction"]["p"] == "1", "8-step example")
    root = Path(__file__).resolve().parent
    grid = list(csv.DictReader((root/"evidence/grid.csv").open()))
    for row in grid:
        n, h, alpha = int(row["n"]), F(row["h"]), F(row["alpha"])
        axis = F()
        for t in range(n+1):
            # Direct two-sided fair-binomial tail by event symmetry.
            fair_tail = min(F(1), F(2*sum(math.comb(n,j) for j in range(min(t,n-t)+1)), 2**n))
            if fair_tail <= alpha:
                axis += math.comb(n,t)*h**t*(1-h)**(n-t)
        require(axis == F(row["A_power"]), "binomial check")
        require(max(F(row["D_size"]),F(row["A_size"])) <= alpha, "size")
        if n==3 and alpha == F(1,20):
            require(F(row["A_power"]) == F(row["D_power"]) == 0, "unattainable 5%")
    balanced = powers(12,F(1,20),(F(3,8),F(1,8),F(3,8),F(1,8)))
    directed = powers(12,F(1,20),(F(3,4),F(1,8),F(0),F(1,8)))
    require(balanced[1]-balanced[0] >= F(1,10) and directed[0]-directed[1] >= F(1,10), "primary endpoints")
    for args in (["counts","4","0","4","0"],["power","12","3/8","1/8","3/8","1/8"]):
        call = subprocess.run([sys.executable,str(root/"compass.py"),*args],capture_output=True)
        require(call.returncode == 0 and json.loads(call.stdout)["n"] in (8,12), f"CLI {args}")
    failures = (["counts","0","0","0","0"],["counts","-1","3","0","0"],["counts","61","0","0","0"],
                ["power","8","1","0","0","1"],["power","8","1","0","1/0","0"],
                ["counts","1","1","1","1","--alpha","1"])
    for args in failures:
        call = subprocess.run([sys.executable,str(root/"compass.py"),*args],capture_output=True)
        require(call.returncode == 2 and b"error:" in call.stderr, f"CLI {args}")
    return {"sequence_oracle":counts,"binomial_power_rows":len(grid),"rotations":"all tables n=1..7",
            "direction_and_axis_tail_oracle":"all attainable tails n=1..7","primary_endpoint_margins":"both >= 1/10",
            "valid_cli":2,"invalid_cli":len(failures)}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
