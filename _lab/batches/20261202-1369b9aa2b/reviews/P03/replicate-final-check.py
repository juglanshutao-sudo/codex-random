"""Check charged insertion rows against independent critical paths and raw aggregates."""
from collections import defaultdict
from pathlib import Path
from itertools import islice
from statistics import mean
from random import Random
import csv
import gzip
import json
import math
import sys
sys.path.insert(0,str(Path.cwd()))
from experiment import instance  # The frozen input generator, not its cost function.

def independent(shop, scale, budget, move_seed):
    jobs = {j["id"]:j for j in shop["jobs"]}
    def cost(order):
        prev = None
        times = [[], []]
        for j in order:
            f = jobs[j]["family"]
            for i,m in enumerate(("m1","m2")):
                times[i].append(jobs[j][m]+(0 if prev is None else scale*shop["setup"][m][prev][f]))
            prev = f
        a,b = times
        return max(sum(a[:i+1])+sum(b[i:]) for i in range(len(a)))
    order = ()
    calls = visits = 0
    for j in sorted(jobs,key=lambda j:(-jobs[j]["m1"]-jobs[j]["m2"],j)):
        options = [order[:i]+(j,)+order[i:] for i in range(len(order)+1)]
        score, order = min((cost(opt),opt) for opt in options)
        calls += len(options)
        visits += sum(map(len,options))
    start = score
    moves = [(a,b) for a in range(len(order)) for b in range(len(order)) if b not in (a,a-1)]
    rng = Random(move_seed)
    while calls < budget:
        rng.shuffle(moves)
        for a,b in islice(moves,budget-calls):
            candidate = list(order)
            candidate.insert(b,candidate.pop(a))
            v = cost(candidate)
            if v<score:
                score,order = v,tuple(candidate)
            calls += 1
            visits += len(candidate)
    return start,score,calls,visits

with gzip.open("evidence/v3/charged.csv.gz","rt") as file:
    raw = [{k:int(v) for k,v in r.items()} for r in csv.DictReader(file)]
for r in Random(2026120303).sample(raw,300):
    assert independent(instance(r["shop_seed"]),r["scale"],r["budget"],r["move_seed"]) == tuple(
        r[k] for k in ("insertion_start","insertion_end_makespan","insertion_calls","insertion_job_visits"))
summary = json.loads(Path("evidence/v3/summary.json").read_text())
for s in summary:
    sub = [r for r in raw if (r["scale"],r["budget"])==(s["scale"],s["budget"])]
    shops = defaultdict(list)
    for r in sub:
        shops[r["shop_seed"]].append(r)
        assert r["insertion_calls"]==r["budget"] and r["insertion_job_visits"] == 91+6*(r["budget"]-21)
    assert len(shops)==16 and all(len(group)==96 for group in shops.values())
    for arm in ("insertion","johnson","family"):
        value = mean(mean(100*(r[arm+"_end_makespan"]/r["opt"]-1) for r in group) for group in shops.values())
        assert math.isclose(value,s[arm+"_mean_gap_pct"],abs_tol=1e-12)
    if s["scale"]==8 and s["budget"]==24:
        sums=[sum(r["insertion_end_makespan"]-r["johnson_end_makespan"] for r in g) for g in shops.values()]
        counts=[sum(n<0 for n in sums), sums.count(0), sum(n>0 for n in sums)]
        assert counts == [14,0,2]
        print("At scale 8 and budget 24: win/tie/loss",counts,"insertion mean gap",s["insertion_mean_gap_pct"])
print(len(raw),"cost records; independent scoring, insertion and moves reproduced all 300 selected rows.")
