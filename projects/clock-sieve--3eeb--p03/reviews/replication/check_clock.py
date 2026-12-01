"""Independent checks. Pass an extracted clock-sieve source tree and fresh output."""
import csv
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from statistics import median
import subprocess
import sys

source = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
subprocess.run([sys.executable, "study.py", str(out)], cwd=source, capture_output=True, check=True)
digests = {}
for file in sorted((source/"evidence/study").glob("*")):
    actual = (out/file.name).read_bytes()
    assert actual == file.read_bytes(), file
    digests[file.name] = hashlib.sha256(actual).hexdigest()

with (out/"runs.csv").open() as handle:
    rows = list(csv.DictReader(handle))
primary = {}
for k in (-40, 0, 40):
    select = [r for r in rows if r["scenario"] == "rising" and r["span_s"] == "600" and int(r["truth_ppm"]) == k]
    assert sorted(int(r["seed"]) for r in select) == list(range(1000, 1032))
    errors = {m:[abs(float(r[m])-k) for r in select] for m in ["anchor","ols","lp"]}
    wins = sum(a < b for a,b in zip(errors["anchor"], errors["ols"]))
    primary[k] = [wins, *(median(errors[m]) for m in ["anchor","ols","lp"])]
    assert wins >= 26 and primary[k][1] <= min(2,primary[k][2]/2)

sys.path.insert(0, str(source))
from model import twins
from sieve import estimate
a,b,d = twins()
assert len(a)==len(b)==len(d)==600 and a==b
origin = a[0][0]
for (tx,rx),(da,db) in zip(a,d):
    assert min(da,db)>=0
    ta = tx-origin
    assert Fraction(1000050,1000000)*(ta+da)==ta+db==rx-origin-31*10**9

# A different slope pair, decreasing positive path, fractional ns physical arrivals.
fast=Fraction(100,100)
slow=Fraction(99993,100000)
other=[]
dmin=None
for i in range(613):
    tx=997_000_000*i
    fixed=48_000_000 + i%3*70_000
    arrival=slow*(tx+fixed)
    decreasing=arrival/fast-tx
    dmin=decreasing if dmin is None else min(dmin,decreasing)
    assert decreasing>=0 and int(arrival)==int(fast*(tx+decreasing))
    other.append((tx,int(arrival)))
est=estimate(other)
assert all(max(abs(v),abs(v+70))>=35 for v in est.values())

# With every probe on an exact rising delay floor, even noiseless data can
# report an apparent +80 ppm skew while the physical clock is exact.
floor=[(i*10**9, 8_000_000+i*(10**9+80_000)) for i in range(600)]
floor_est=estimate(floor)
assert all(abs(v-80)<1e-9 for v in floor_est.values())
print(json.dumps({"python":sys.version.split()[0],"rows":len(rows),"file_digests":digests,
                  "primary_wins_medae_anchor_ols_lp":primary,"h2_fraction_exact_pairs":len(a),
                  "other_physical_truths_ppm":[0,-70],"other_positive_min_ns":float(dmin),
                  "other_estimates_ppm":est,"exact_path_drift_estimates_ppm":floor_est},indent=2))
