"""Run from the pinned project directory against its public CLI and saved trials."""
import csv
import itertools
import json
import subprocess
import sys
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from statistics import mean

def cli(*args, profile=None, status=0):
    result = subprocess.run([sys.executable, "-B", "panel.py", *args], input=json.dumps(profile),
                            text=True, capture_output=True)
    assert result.returncode == status, result
    return json.loads(result.stdout) if not status else result.stderr.strip()

@lru_cache(None)
def dis(order, ballot):
    return sum(ballot.index(a) > ballot.index(b) for a,b in itertools.combinations(order,2))

def oracle(profile):
    orders = list(itertools.permutations(sorted(profile["candidates"])))
    groups = Counter(b["group"] for b in profile["ballots"])
    out = {}
    for mode in ("ballot","group"):
        counts = Counter()
        for b in profile["ballots"]:
            counts[tuple(b["order"])] += Fraction(1, groups[b["group"]] if mode == "group" else 1)
        by_head = {}
        for order in orders:
            cost = sum(dis(order, ballot)*weight for ballot,weight in counts.items())
            by_head[order[0]] = min(by_head.get(order[0],(cost,order)),(cost,order))
        best,witness = min(by_head.values())
        winners = sorted(h for h in by_head if by_head[h][0] == best)
        out[mode] = {"objective":str(best), "loss_by_first":{h:str(v[0]) for h,v in by_head.items()},
                     "winners": winners, "witness":list(witness)}
        if "truth" in profile:
            out[mode]["credit"] = str(Fraction(int(profile["truth"][0] in winners),len(winners)))
            out[mode]["witness_distance"] = dis(witness,tuple(profile["truth"]))
    return out

main = Path(sys.argv[1])
for filename in ("trials.csv","counterexamples.json","summary.json"):
    assert (main/filename).read_bytes() == (Path("evidence")/filename).read_bytes()
print("Default CSV and both JSON files match exactly.")
rows = list(csv.DictReader((main/"trials.csv").open()))
assert len(rows)==480
for cell in dict.fromkeys(r["cell"] for r in rows):
    deltas = [Fraction(r["group_credit"])-Fraction(r["ballot_credit"]) for r in rows if r["cell"]==cell]
    print(cell,"n",len(deltas),"mean",mean(deltas),"wins/losses/ties",
          [sum(d>0 for d in deltas),sum(d<0 for d in deltas),sum(d==0 for d in deltas)])
fixture={"candidates":["中","α","A"],"ballots":[{"group":str(i),"order":x} for i,x in
          enumerate([["中","α","A"],["α","A","中"],["A","中","α"]])],"truth":["α","A","中"]}
actual=cli("analyze","-",profile=fixture)
assert actual==oracle(fixture)
print("Unicode 3-cycle",json.dumps(actual["group"],ensure_ascii=False,sort_keys=True))
print("Malformed ballot",cli("analyze","-",profile={**fixture,"ballots":[{"group":"g","order":["中","中","A"]}]},status=2))
for bucket in ("independent","shared"):
    deltas=[]
    for seed in range(39300,39348):
        p=cli("simulate","--seed",str(seed),"--sizes","13","1","1","1","--regime",bucket)
        target = oracle(p)
        assert cli("analyze","-",profile=p)==target
        deltas.append(Fraction(target["group"]["credit"])-Fraction(target["ballot"]["credit"]))
    print("Fresh individually verified 5-name profiles",bucket,len(deltas),"mean gain",str(mean(deltas)))
# A larger independent seed block estimates stability. The oracle above audits the solver.
from statistics import stdev
import math
sys.path.insert(0, str(Path.cwd()))
from panel import simulate, analyze
for regime in ("independent","shared"):
    deltas=[]
    for seed in range(50000,50512):
        scores=analyze(simulate(seed,[13,1,1,1],regime))
        deltas.append(float(Fraction(scores["group"]["credit"])-Fraction(scores["ballot"]["credit"])))
    print("Additional 512 disjoint seeds",regime,"mean",mean(deltas),"SE",stdev(deltas)/math.sqrt(len(deltas)))
