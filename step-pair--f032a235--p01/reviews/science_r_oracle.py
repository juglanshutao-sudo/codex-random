"""Independent exact matrix oracle. Pass a Step Pair results directory."""
import csv
import math
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

import numpy as np


def mul(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)) for i in range(2))


def step(s):
    kick = ((1, 0), (-s / 2, 1))
    drift = ((1, s), (0, 1))
    return mul(mul(kick, drift), kick)


def exact(a, b):
    M = mul(step(b), step(a))
    t = (M[0][0] + M[1][1]) / 2
    det = M[0][0] * M[1][1] - M[0][1] * M[1][0]
    assert det == 1
    tag = "exponential" if abs(t) > 1 else "bounded" if abs(t) < 1 or M == ((-1, 0), (0, -1)) else "linear"
    return M, t, tag


def diagnostic(M, n):
    A = np.array(M, dtype=float)
    cumulative = np.maximum.accumulate([math.log(np.linalg.norm(np.linalg.matrix_power(A, k))) for k in range(n+1)])
    a = cumulative[n//2] - cumulative[n//4]
    b = cumulative[n] - cumulative[n//2]
    if max(a,b) <= math.log(1.03):
        return "bounded"
    if max(abs(a-math.log(2)),abs(b-math.log(2))) <= .12:
        return "linear"
    if b >= 1 and abs(b-2*a) <= .15*max(1,b):
        return "exponential"
    return "unresolved"


folder = Path(sys.argv[1])
counts = Counter()
errors = []
for name in ("grid", "off_grid"):
    with (folder / (name+".csv")).open() as stream:
        for row in csv.DictReader(stream):
            M, t, tag = exact(F(row["u"]),F(row["w"]))
            assert t == F(row["c_exact"]) and tag == row["label"]
            if name == "grid":
                counts[tag] += 1
            errors.append(abs(float(row["g_cycle"]) - (math.acosh(float(abs(t))) if tag == "exponential" else 0)))
print("exact checked", len(errors), "grid classes", dict(counts), "max growth error", max(errors))
M, t, tag = exact(F(8,5), F(9,10))
v = ((F(20),), (F(-9),))
# Eigenvector with multiplier -1, in contrast with linear generic norms.
print("Jordan witness input",v, "output", tuple(sum(r[k]*v[k][0] for k in range(2)) for r in M))
for delta in (F(-1,10**9), F(1,10**9)):
    M,t,tag=exact(F(8,5),F(9,10)+delta)
    print("near-edge offset",delta,"theory",tag,"512-window",diagnostic(M,512))
