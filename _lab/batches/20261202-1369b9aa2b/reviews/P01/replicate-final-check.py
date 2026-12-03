"""Run in the frozen clock project after reproducing the reference experiment."""
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
from statistics import mean, stdev
import csv
import json
import math

cfg = json.loads(Path("examples/bench.json").read_text())
report = json.loads(Path("evidence/reference.json").read_text())
rows = defaultdict(list)
with open("evidence/reference-trials.csv") as f:
    for row in csv.DictReader(f):
        rows[row["scenario"], float(row["sigma_B"])].append(row)
vectors = [(1, -1, 0), (1, 0, -1)]
for group in report["results"]:
    name = group["scenario"]
    l = cfg["scenarios"][name]
    for cell in group["cells"]:
        b = cell["sigma_B"]
        ref = cell["reference"]
        s = [F(str(x)) for x in [cfg["sigma"][0], b, cfg["sigma"][2]]]
        S = [[(s[i]**2 if i == j else 0)+l[i]*l[j] for j in range(3)] for i in range(3)]
        def bilinear(x, y):
            return sum(x[i]*S[i][j]*y[j] for i in range(3) for j in range(3))
        u, v = vectors
        p, q, h = bilinear(u,u), bilinear(v,v), bilinear(u,v)
        target = S[0][0]
        direct = p if ref == "B" else q
        delta = (p*q+h*h-2*direct**2)/(report["n"]-1)+(h-target)**2-(direct-target)**2
        assert math.isclose(float(delta),cell["analytic_delta"],abs_tol=2e-12)
        paired = []
        for r in rows[name,b]:
            target_r, hat, direct_r = map(float, [r["truth_A"],r["hat_A"],r["baseline_A"+ref]])
            paired.append((hat-target_r)**2-(direct_r-target_r)**2)
        assert math.isclose(mean(paired),cell["paired_delta"],abs_tol=1e-12)
        assert math.isclose(stdev(paired)/math.sqrt(len(paired)),cell["paired_se"],abs_tol=1e-12)
    print(name, len(group["cells"]), "cells; crossings", group["bracketed_crossings"])
print("Every comparison matched exact rational matrix theory and a fresh paired-loss aggregate.")
