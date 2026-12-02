"""Run from the study root. Enumerate actual subsets through the public entry point."""
import csv
import itertools
import json
import math
import subprocess
import sys
from collections import Counter
from fractions import Fraction as F


def enumeration(labels, k):
    maxima = [max(s) for s in itertools.combinations(labels, k)]
    estimates = (maxima, [F((k+1)*m, k)-1 for m in maxima])
    data = {}
    for name, values in zip(("maximum", "corrected"), estimates):
        for target, truth in (("eligible_count", len(labels)), ("label_endpoint", max(labels))):
            errors = [v-truth for v in values]
            data[name+"_"+target+"_mse"] = F(sum(e**2 for e in errors),len(errors))
            data[name+"_"+target+"_bias"] = F(sum(errors),len(errors))
    return Counter(maxima), data


with open("evidence/grid.csv") as f:
    rows = list(csv.DictReader(f))
cache = {}
for row in rows:
    n, k, after, gap = (int(row[key]) for key in ["eligible_count", "k", "after", "gap"])
    labels = tuple(range(1, after+1)) + tuple(range(after+1+gap,n+1+gap))
    if (labels,k) not in cache:
        cache[labels,k] = enumeration(labels,k)
    hist, data = cache[labels,k]
    assert math.comb(n,k) == int(row["subsets"])
    assert all(F(row[key]) == value for key, value in data.items())
    assert F(row["count_mse_delta"]) == data["corrected_eligible_count_mse"]-data["maximum_eligible_count_mse"]
print("All eight bias/risk statistics and risk differences match in", len(rows), "grid rows")

labels = [15,2,9,18,6,7,27]
for k in range(1,len(labels)+1):
    r = subprocess.run([sys.executable,"shelf.py","analyze","-","--json"],
        input=json.dumps({"labels":labels,"k":k}),capture_output=True,text=True,check=True)
    record = json.loads(r.stdout)
    hist, data = enumeration(labels,k)
    assert hist == {x["maximum"]:x["subsets"] for x in record["law"]}
    for name, estimator in record["estimators"].items():
        for target, values in estimator["risk"].items():
            for key, value in values.items():
                assert F(value) == data[f"{name}_{target}_{key}"]
    if k in (1,3,7):
        print("multi-gap list, k",k,"delta",data["corrected_eligible_count_mse"]-data["maximum_eligible_count_mse"])
r = subprocess.run([sys.executable,"shelf.py","witness","1","2","3","--json"],
    capture_output=True,text=True,check=True)
worlds = json.loads(r.stdout)["worlds"]
assert [w["printed_count"] for w in worlds] == [3,4,4]
assert worlds[0]["eligible_labels"] == worlds[2]["eligible_labels"] == [1,2,3]
print("consecutive observed sample [1,2,3]: counts and probabilities",
      [(w["printed_count"],w["sample_probability"]) for w in worlds])
