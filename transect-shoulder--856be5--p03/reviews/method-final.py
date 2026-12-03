"""Independent checks of flat-edge fitting, the primary comparison and calibration."""
import csv
import io
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

import mpmath as mp
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from model import fit

mp.mp.dps = 80
width = mp.mpf(49)
for ys in [[40.,24.,15.],[40.,24.,math.nextafter(15,0)],
           [math.nextafter(40,0),math.nextafter(24,100),15.],
           [math.nextafter(40,100),24.,15.]]:
    q = sum(mp.mpf(y)**2 for y in ys)/(len(ys)*width**2)
    got = fit(ys,1,49)
    if 3*q >= 1:
        assert got["status"] == "flat" and got["sigma_m"] is None
    else:
        def score(t):
            norm = mp.hyp1f1(mp.mpf(1)/2,mp.mpf(3)/2,-t)
            return mp.hyp1f1(mp.mpf(3)/2,mp.mpf(5)/2,-t)/(3*norm)-q
        t = mp.findroot(score, (mp.mpf(0),mp.mpf("1e-12")))
        reference = float(width/mp.sqrt(2*t))
        assert math.isclose(got["sigma_m"],reference,rel_tol=1e-12)
        print("near-flat MP reference", ys,reference,got["sigma_m"])
    print("distance sample",ys,got["status"],got["esw_m"],got["corrected_per_km2"])

with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp)/"data.csv"
    for data in ["distance_m,distance_m\n99,1\n","distance_m\n5e-324\n","distance_m\n"]:
        src.write_text(data)
        result = subprocess.run([sys.executable,"transect.py","fit",str(src),"--length-km","1","--width-m","100"],
                                capture_output=True,text=True)
        if data=="distance_m\n":
            assert json.loads(result.stdout)["status"]=="empty"
        else:
            assert result.returncode==2 and "Traceback" not in result.stderr
        print("CSV input",data.splitlines(),result.returncode,result.stderr.strip())

rows = list(csv.DictReader(open("demo/study/replicates.csv")))
for length in (1,80):
    group = [r for r in rows if (r["length_km"],r["sigma_true_m"],r["g0"]) == (str(length),"50","1") and int(r["n"])>=3]
    diff = [abs(float(r["strip_per_km2"])-30)-abs(float(r["corrected_per_km2"])-30) for r in group]
    avg = statistics.mean(diff)
    half = 1.96*statistics.stdev(diff)/len(diff)**.5
    print("paired MAE difference",length,len(diff),avg,avg-half,avg+half)

def calibration(n,count):
    live = subprocess.check_output([sys.executable,"calibrate.py","--replicates",str(n),"--calibration-size",str(count)],text=True)
    return list(csv.DictReader(io.StringIO(live)))

live = calibration(300,160)
assert live == list(csv.DictReader(open("evidence/v3/calibration.csv")))
for common,block in [(1,live[:300]),(.8,live[300:])]:
    for row in block:
        seed = int(row["seed"])
        stream = np.random.SeedSequence([83510,seed]).spawn(2)[0]
        u, a, b = np.random.default_rng(stream).random((3,160))
        first = (u<common)&(a<.65/common)
        second = (u<common)&(b<.75)
        nb, overlap = np.count_nonzero(second),np.count_nonzero(first & second)
        assert (nb,overlap)==(int(row["n_b"]),int(row["n_both"]))
        assert math.isclose(float(row["calibrated"]),float(row["single"])*nb/overlap)
        assert row["single"] == live[seed]["single"]
    print("paired calibration",common,len(block),statistics.mean(float(r["single"]) for r in block),
          statistics.mean(float(r["calibrated"]) for r in block), "theoretical target",30*common)
tiny = calibration(20,1)
missing = [r for r in tiny if int(r["n_both"]) == 0]
assert missing and all(r["calibrated"]=="" for r in missing)
print("one calibration individual",len(missing),"unreportable among",len(tiny))
