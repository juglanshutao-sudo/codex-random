"""Run from a pinned Octave Trace project directory."""
import csv
import gzip
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np

data = Path("evidence")
assert (data/"main/model.json").read_bytes() == (data/"frozen/odd.json").read_bytes()
release = json.loads((data/"shifts/shifts.json").read_text())
for key, value in release["model_sha256"].items():
    assert hashlib.sha256((data/"frozen"/(key+".json")).read_bytes()).hexdigest() == value

groups = defaultdict(list)
with gzip.open(data/"shifts/shift-frames.csv.gz", "rt") as handle:
    for row in csv.DictReader(handle):
        error = 1200 * math.log2(float(row["estimate_hz"]) / int(row["f0"]))
        event = abs(abs(error)-1200) < 50
        assert event == bool(int(row["event"]))
        key = row["family"], int(row["unit_id"]), row["condition"]
        loss = [(float(row["p_"+m])-event)**2 for m in ("ordinary","odd")]
        groups[key].append((int(row["end_ms"]), *loss))
assert len(groups) == 576 * 4
assert all(sorted(v[0] for v in values) == list(range(64,145,10)) for values in groups.values())
for condition, reported in release["conditions"].items():
    per_clip = [np.mean([x[1]-x[2] for x in values]) for k, values in groups.items()
                if k[2] == condition]
    effect = np.mean(per_clip)
    assert abs(effect - reported["ordinary_minus_odd"]) < 1e-9
    print(condition, len(per_clip), round(effect, 9))
unit_changes = []
for family in sorted({k[0] for k in groups}):
    changes = []
    for unit in sorted({k[1] for k in groups if k[0] == family}):
        def odd_loss(condition):
            return statistics.mean(v[2] for v in groups[(family, unit, condition)])
        changes.append(odd_loss("known_pink") - odd_loss("known_white"))
    assert len(changes) == 144
    unit_changes.append(changes)
rng = np.random.default_rng(441)
replicates = [rng.choice(values, size=(5000, 144)).mean(1) for values in unit_changes]
print("odd known-pitch pink minus white", np.mean(unit_changes),
      np.quantile(np.mean(replicates, axis=0), [.025, .975]))

import sys
sys.path.insert(0,str(Path.cwd()))
from pitch import synth,analyze,MIN_LAG,MAX_LAG,RATE,WINDOW,HOP
for (family,f0,snr,odd,n),index in [(('inverse',110,0,-30,2),8),(('formant',400,10,-18,7),1),(('exponential',220,20,0,4),0)]:
 x=synth(family,f0,snr,odd,n)
 t,p,_,_=analyze(x)
 y=x[HOP*index:HOP*index+WINDOW];y=y-y.mean()
 c=np.array([np.dot(y[:-k],y[k:])/(np.linalg.norm(y[:-k])*np.linalg.norm(y[k:])) for k in range(1,MAX_LAG+2)])
 peaks=[k for k in range(MIN_LAG,MAX_LAG+1) if c[k-1]>=c[k-2] and c[k-1]>c[k] and c[k-1]>0]
 k=next(k for k in peaks if c[k-1]>=.92*max(c[j-1] for j in peaks))
 ka=k+np.clip((c[k-2]-c[k])/(2*(c[k-2]-2*c[k-1]+c[k])),-.5,.5)
 hz=RATE/np.clip(ka,MIN_LAG,MAX_LAG)
 print('raw direct NCCF Hz',round(hz,9),'vs shipped',round(p[index],9))
 assert abs(hz-p[index])<1e-9
 # Mutating after end of this frame cannot affect this probability's inputs.
 x2=x.copy();x2[HOP*index+WINDOW:]=31.
 a=analyze(x);b=analyze(x2)
 np.testing.assert_array_equal(a[2][index],b[2][index])
print('3 independent direct autocorrelations, including 0 dB, plus causal feature probes passed')
