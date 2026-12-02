"""Independent checks on recorded outcomes and the published experimental claims."""
import argparse
import csv
import gzip
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.special import lambertw
from scipy.stats import norm

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path, help="directory containing frozen P03 and P04")
root = parser.parse_args().checkout
p03 = root / "counter-eclipse--fd6--p03" / "results"
p04 = root / "disparity-horizon--fd6--p04" / "evidence/full"
outcomes = defaultdict(Counter)
seed_scores = defaultdict(lambda: Counter())
cell_fields = "group x duration open_fraction nominal actual model".split()
with gzip.open(p03 / "trials.csv.gz", "rt") as stream:
    total = 0
    max_error = 0
    for row in csv.DictReader(stream):
        total += 1
        flux = float(row["x"])
        exposure = float(row["duration"])
        share = float(row["open_fraction"])
        trans = float(row["nominal"])
        estimates = {}
        for method, a in (("open",1), ("filtered",trans)):
            freq = int(row[method + "_full"])/exposure
            roots = []
            if 0 < freq < 1/math.e:
                roots = [-lambertw(-freq, branch).real/a for branch in (0,-1)]
            elif freq == 1/math.e:
                roots = [1/a]
            assert len(roots) == int(row[method+"_nroots"])
            if roots:
                assert abs(roots[-1]-float(row[method+"_upper"])) < 1e-10
            estimates[method] = roots[0] if roots else None
        first = int(row["open_part"])/(exposure*share)
        second = int(row["filtered_part"])/(exposure*(1-share))
        ratio = math.log(second/(first*trans))/(1-trans) if first and second else -1
        estimates["dual"] = ratio if ratio > 0 else None
        cell = tuple(row[key] for key in cell_fields)
        for method, value in estimates.items():
            status = row[method+"_status"]
            assert (status == "ok") == (value is not None)
            correct = False
            if value is not None:
                max_error = max(max_error,abs(value-float(row[method+"_rate"])))
                assert max_error < 1e-10
                correct = ((int(value>1))-(int(value<1))) == ((flux>1)-(flux<1))
            result = outcomes[cell+(method,)]
            result["valid"] += value is not None
            result["rejected"] += value is None
            if flux != 1:
                result["correct"] += correct
                result["wrong"] += (value is not None) and not correct
            if row["group"] == "primary":
                seed_scores[int(row["seed_index"])][method] += int(correct)
with (p03/"summary.csv").open() as stream:
    for row in csv.DictReader(stream):
        cell = tuple(row[k] for k in cell_fields)
        counts = outcomes[cell+(row["method"],)]
        for k in counts:
            assert int(row[k]) == counts[k]
print("P03",total,"trials",len(outcomes),"method/condition records, max rate error",max_error)
print("P03 primary",sum(seed_scores.values(),Counter()))
for m in ("open","filtered"):
    print("P03 paired dual minus",m,Counter((s["dual"]-s[m])/2 for s in seed_scores.values()))

noise = {seed:np.random.default_rng(seed).standard_normal(65536) for seed in (4101,4102,4103)}
c = norm.isf(.025)
primary_joint = Counter()
nrecords = 0
with (p04/"counts.csv").open() as stream:
    for row in csv.DictReader(stream):
        nrecords += 1
        truth,bias,sd,step,phase = [float(row[k]) for k in ("r","bias","sd","h","phase")]
        y = truth+bias+sd*noise[int(row["seed"])]
        if step:
            # Exactly half goes upward; continuous latent draws do not hit ties here.
            y = truth+step*(np.floor((y-truth)/step+phase+.5)-phase)
        delta = (y>0)&(np.abs(y*(y-truth))<=c*truth)
        if row["method"]=="delta":
            hit = delta
            absent = y<=0
            unbounded = np.zeros(len(y),dtype=bool)
            if row["noise"]=="nominal" and truth==2 and step==0:
                inv = np.abs(y-truth)<=c
                primary_joint.update(Counter(zip(inv.tolist(),hit.tolist())))
        else:
            rad = c+(step*.5 if row["method"]=="expanded" else 0)
            hit = np.abs(y-truth)<=rad
            absent = y<=-rad
            unbounded = (~absent)&(y<=rad)
        assert int(hit.sum())==int(row["hit"])
        assert int(absent.sum())==int(row["empty"])+int(row["withheld"])
        assert int(unbounded.sum())==int(row["unbounded"])
        assert len(y)-int(absent.sum())-int(unbounded.sum())==int(row["finite"])
print("P04",nrecords,"rows checked for hit, absence, finite and unbounded counts",sorted(primary_joint.items()))
y = np.array(list(primary_joint.keys()),dtype=int)
w = np.array(list(primary_joint.values()))
n = w.sum()
s = np.average(y,weights=w,axis=0)
diff = y[:,0]-y[:,1]
summed = y.sum(axis=1)
lo = []
for value in (diff,1.9-summed):
    m = np.average(value,weights=w)
    var = (w*(value-m)**2).sum()/(n-1)
    lo.append(m-c*math.sqrt(var/n))
print("P04 primary coverages",*s,"gain",abs(s[1]-.95)-abs(s[0]-.95),"simultaneous lower bound",min(lo))
