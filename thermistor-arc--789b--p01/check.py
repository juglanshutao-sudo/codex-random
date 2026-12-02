"""Reopen the actual CLI exports; independently evaluate anchors and table partition."""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))

p = Path(sys.argv[1])
ds = json.loads((p/"manifest.json").read_text())
assert ds["source_sha256"] == hashlib.sha256(Path("arc.py").read_bytes()).hexdigest()
assert ds["table_sha256"] == hashlib.sha256(Path("data/omega44006.csv").read_bytes()).hexdigest()
assert ds["common_holdout_c"] == sorted(set(range(-20,101))-{-20,0,30,40,50,80,100})
points, fits, summaries = (read(p/file) for file in ("points.csv","fits.csv","regions.csv"))
assert len(points) == 684 and len(fits) == 42 and len(summaries) == 24
for row in fits:
    a,b,c = [float(row[k]) for k in ("a","b","c")]
    for temp,res in zip(map(int,row["anchors_c"].split()),map(float,row["cal_ohm"].split())):
        x = math.log(res)
        assert abs(1/(a+b*x+c*x**3)-273.15-temp) < 1e-8
for label in {(r["layout"],r["model"]) for r in fits}:
    sample = [r for r in points if (r["layout"],r["model"])==label]
    assert [int(r["temp_c"]) for r in sample] == ds["common_holdout_c"]
    for s in (s for s in summaries if (s["layout"],s["model"])==label):
        subset = [r for r in sample if s["region"] in ("all",r["region"])]
        assert len(subset) == int(s["n"])
        if subset:
            errors = [float(r["nominal_error_c"]) for r in subset]
            assert math.isclose(float(s["rmse_c"]),math.sqrt(sum(e*e for e in errors)/len(errors)))
            assert max(map(abs,errors)) == float(s["max_abs_c"])
            assert max(abs(float(r[k])) for r in subset for k in ("joint_lo_c","joint_hi_c")) == float(s["joint_max_abs_c"])
        else:
            assert not s["rmse_c"]
print("Reopened 684 point records, 42 fits and 24 regional results; checked anchor equations and holdout metrics.")
