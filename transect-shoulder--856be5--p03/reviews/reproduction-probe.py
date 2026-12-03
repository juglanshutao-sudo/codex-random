"""Independent reanalysis by /root/research_replication_final. Run from project root."""
import argparse
import csv
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path
from statistics import mean
import subprocess
import sys
import tempfile

from scipy.integrate import quad
from scipy.optimize import brentq

args = argparse.ArgumentParser()
for name in ("main","extra","v1"):
    args.add_argument(name, type=Path)
a = args.parse_args()
for name in ("config.json","summary.csv","replicates.csv","ridge.csv","single_hit.csv","density.png"):
    data = (a.main/name).read_bytes()
    frozen = (Path("demo/study")/name).read_bytes()
    print("current/V1 equal to bundled", name, data == frozen, (a.v1/name).read_bytes() == frozen,
          hashlib.sha256(data).hexdigest()[:16])
    assert data == frozen == (a.v1/name).read_bytes()
assert a.extra.read_bytes() == Path("evidence/v3/calibration.csv").read_bytes()
def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f))

observed = [float(r["distance_m"]) for r in rows(Path("demo/survey/detections.csv"))]
def est_sigma(sample, width):
    m2 = mean(x*x for x in sample)
    def deviation(s):
        denom = quad(lambda y: math.exp(-.5*(y/s)**2), 0, width)[0]
        num = quad(lambda y: y*y*math.exp(-.5*(y/s)**2), 0, width)[0]
        return num/denom - m2
    return brentq(deviation, 1, 1e5)
sg = est_sigma(observed,100)
mu = quad(lambda y: math.exp(-.5*(y/sg)**2),0,100)[0]
d = len(observed)/(2*80*mu/1000)
demo = json.loads(Path("demo/survey/survey.json").read_text())
assert abs(d - demo["fit"]["corrected_per_km2"]) < 1e-8
print("quadrature + independent score root", len(observed), sg, mu, d)

groups = rows(a.main/"replicates.csv")
for length in (1,80):
    eligible = [r for r in groups if int(r["length_km"]) == length and
                float(r["sigma_true_m"]) == 50 and float(r["g0"]) == 1 and int(r["n"]) >= 3]
    gain = mean(abs(float(r["strip_per_km2"])-30) - abs(float(r["corrected_per_km2"])-30) for r in eligible)
    print("paired primary/control",length,len(eligible),gain)
    assert (gain > 0) == (length == 80)

cal = rows(a.extra)
by_seed = {}
for common in (1,.8):
    rg = [r for r in cal if float(r["shared_availability"]) == common]
    for r in rg:
        seed = int(r["seed"])
        val = float(r["single"])
        assert val == by_seed.setdefault(seed, val)
        assert abs(val * int(r["n_b"])/int(r["n_both"]) - float(r["calibrated"])) < 1e-12
    print("availability/mean single/calibrated",common,mean(float(r["single"]) for r in rg),
          mean(float(r["calibrated"]) for r in rg))
    assert len(rg) == 300

with tempfile.TemporaryDirectory() as td:
    case = Path(td)/"obs.csv"
    def run(text,width="49",length="1"):
        case.write_text(text)
        return subprocess.run([sys.executable, "-B", "transect.py", "fit", str(case),
                               "--length-km", length, "--width-m", width], capture_output=True, text=True)
    # An independently constructed exact equality and the two nearest represented perturbations.
    # (1^2+4^2+8^2)=9^2=81, hence the normalized second moment is one third.
    for v in [math.nextafter(8,0), 8., math.nextafter(8,math.inf)]:
        text = f"distance_m\n1\n4\n{v}\n"
        r = run(text,"9")
        expected = "flat" if 1+16+Fraction(v)**2 >= 81 else "interior"
        result = json.loads(r.stdout)
        print("score boundary",v,expected,result["status"],result["sigma_m"])
        assert r.returncode == 0 and result["status"] == expected
    r = run("distance_m,distance_m\n2,7\n")
    print("duplicate heading",r.returncode,r.stderr.strip())
    assert r.returncode == 2
    r = run("distance_m\n1e-320\n", "10", "1")
    print("tiny width diagnostic",r.returncode,r.stderr.strip())
    assert r.returncode == 2
    # Single detections approaching the line at fresh distances.
    ds = [float(json.loads(run("distance_m\n"+str(v)+"\n","100").stdout)["corrected_per_km2"])
          for v in (.2,.002)]
    print("single-hit counterexample",ds,"ratio",ds[1]/ds[0])
    assert abs(ds[1]/ds[0] - 100) < 1e-10

