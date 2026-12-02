"""Run with the P02 project directory as working directory."""
import csv
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import permutations
from statistics import mean

games = dict(center=([1]*5,3),edge=([1]*5,1),mixed=([5,3,2,1,1],7),
             super=([5,3,2,1,1],10),dominant=([9,3,2,1,1],9),dummy=([4,3,2,0],6))
summary = list(csv.DictReader(open("evidence/summary.csv")))
risk = {}
for name,(w,q) in games.items():
    def pivot(p):
        acc = 0
        for i in p:
            acc += w[i]
            if acc>=q:
                return i
    draws = [(pivot(p),pivot(p[::-1])) for p in permutations(range(len(w)))]
    n = len(draws)
    prob = [F(sum(a==i for a,b in draws),n) for i in range(len(w))]
    c = sum(v*v for v in prob)
    duplicate = F(sum(a==b for a,b in draws),n)
    risk[name] = (prob,1-c,1+duplicate-2*c)
    print(name, risk[name][2]/(1-c) if c!=1 else "zero/zero")
observed = defaultdict(list)
for r in csv.DictReader(open("evidence/runs.csv")):
    name, b = r["game"], int(r["budget"])
    counts = list(map(int, r["counts"].split()))
    assert sum(counts)==b
    loss = sum((F(x,b)-p)**2 for x,p in zip(counts,risk[name][0]))
    assert abs(float(loss)-float(r["squared_loss"]))<1e-14
    observed[name,b,r["method"]].append(loss)
for r in summary:
    name,b = r["game"],int(r["budget"])
    for i,m in enumerate(("iid","reverse"),1):
        assert F(r[m+"_exact"])==risk[name][i]/b
        vals = observed[name,b,m]
        assert len(vals)==256 and abs(float(mean(vals))-float(r[m+"_observed"]))<1e-14
print("verified observations",sum(map(len,observed.values())),"summary cells",len(summary))
