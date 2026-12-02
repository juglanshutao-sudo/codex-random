"""Independent SciPy stochastic-dominance LP and directed-allocation recurrence."""
from fractions import Fraction
from itertools import permutations
from math import factorial
from pathlib import Path
import random
import sys
import numpy as np
from scipy.optimize import linprog

sys.path.insert(0, str(Path.cwd()))
from draw import analyze

def order_counts(profile):
    n = len(profile)
    totals = [[0] * n for _ in range(n)]
    def paths(people, seats):
        if not people:
            return
        for i in people:
            choice = next(s for s in profile[i] if s in seats)
            left = tuple(j for j in people if j != i)
            free = tuple(s for s in seats if s != choice)
            next_states[(left, free)] = next_states.get((left, free), 0) + paths_here
            totals[i][choice] += paths_here * factorial(len(left))
    active = {(tuple(range(n)), tuple(range(n))): 1}
    for _ in range(n):
        next_states = {}
        for (people, seats), paths_here in active.items():
            paths(people, seats)
        active = next_states
    return [[Fraction(x, factorial(n)) for x in row] for row in totals]

def lp_gain(profile, shares):
    n = len(profile)
    eq = np.zeros((2*n,n,n))
    prefix = []
    lower = []
    for i, order in enumerate(profile):
        eq[i,i,:] = 1
        eq[n+i,:,i] = 1
        for k in range(1,n):
            row = np.zeros((n,n))
            row[i,list(order[:k])] = 1
            prefix.append(row.flatten())
            lower.append(sum(shares[i][s] for s in order[:k]))
    prefix = np.array(prefix)
    result = linprog(-prefix.sum(axis=0), A_ub=-prefix, b_ub=-np.array(lower,dtype=float),
                     A_eq=eq.reshape((2*n,n*n)), b_eq=np.ones(2*n), bounds=(0,None))
    assert result.success
    return -result.fun-float(sum(lower))

profiles = [["ABCD","ABCD","BACD","BCAD"],["ABCD","ABCD","BCAD","BCAD"]]
rng = random.Random(20261202)
for n in (3,4,5):
    orders = ["".join(x) for x in permutations("ABCDE"[:n])]
    profiles.extend([rng.choices(orders,k=n) for _ in range(20)])
cycles = {"RSD":0,"PS":0}
for i, rows in enumerate(profiles):
    ranks = [[ord(s)-65 for s in row] for row in rows]
    out = analyze(rows)
    for key in cycles:
        shares = [list(map(Fraction,row)) for row in out[key]["matrix"]]
        if key == "RSD":
            assert order_counts(ranks) == shares
        gain = lp_gain(ranks, shares)
        assert (gain > 1e-8) == bool(out[key]["trade"])
        cycles[key] += (gain > 1e-8)
        if i < 2:
            print(" ".join(rows), key, f"maximum sum of prefix improvements={gain:.10g}")
print("profiles",len(profiles),"LP improvement counts",cycles)
