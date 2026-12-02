"""Run with the P01 project directory as working directory."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from statistics import median

timings = defaultdict(list)
raw = list(csv.DictReader(open("evidence/v1/trials.csv")))
pairs = {r["id"]: r for r in csv.DictReader(open("evidence/v1/pairs.csv"))}
for trial in raw:
    assert trial["score"] == pairs[trial["id"]]["oracle"]
    timings[trial["id"], trial["method"]].append(int(trial["cpu_ns"]))
ratios = defaultdict(list)
for line in gzip.open("evidence/v1/cases.jsonl.gz"):
    case = json.loads(line)
    left, right = Counter(case["left"]), Counter(case["right"])
    assert sum(v*right[k] for k,v in left.items()) == case["R"]
    s, b = (timings[case["id"], m] for m in ("sparse","bit"))
    assert len(s) == len(b) == 5
    ratios[case["n"],case["order"],case["load"]].append(median(s)/median(b))
for n in (512,1024):
    src = ratios[n,"shuffled",0]
    effect = median(ratios[n,"reversed",16])/median(ratios[n,"shuffled",16])-1
    print(n, "disjoint per-seed", src, "endpoints", median(src), median(ratios[n,"shuffled",n]), "order effect", effect)
print(len(pairs), len(raw))
