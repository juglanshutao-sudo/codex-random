"""Independent numerical review. Run from the project root with python reviews/method-final.py."""
import csv
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import mpmath as mp

sys.path.insert(0, str(Path.cwd()))
from path_scan import path
from thermo import Hull

mp.mp.dps = 94


def free(x, chi):
    return sum(z * mp.log(z) for z in (x, 1 - x) if z) + chi * x * (1 - x)


for c in [math.nextafter(2, 3), 2.0000001, 2.01, 2.5, 3.5, 10., 30.]:
    chi = mp.mpf(c)
    low, high = mp.mpf(0), (1-mp.sqrt(1-2/chi))/2
    for _ in range(300):
        x = (low + high) / 2
        sign = mp.log(x/(1-x)) + chi * (1-2*x)
        if sign < 0:
            low = x
        else:
            high = x
    left = (low+high)/2
    model = Hull(c, 51)
    assert float(left) == model.ref.binodal
    for endpoint in (model.ref.binodal, 1-model.ref.binodal):
        assert model.bulk(endpoint)["continuous"]["phases"] == 1
        for direction in (.5, 0 if endpoint < .5 else 1):
            x = math.nextafter(endpoint, direction)
            exact_x = mp.mpf(x)
            inside = left < exact_x < 1-left
            expected = free(exact_x, chi)-free(left, chi) if inside else mp.mpf(0)
            actual = model.bulk(x)["continuous"]
            assert actual["phases"] == 1 + inside
            assert math.isclose(actual["gain"], float(expected), rel_tol=2e-8)
    print("root & adjacent gain", c, model.ref.binodal)

for delta, status in [(-1e-12,"unresolved"),(0,"unresolved_tie"),(1e-12,"resolved")]:
    model = Hull(4*math.log(2)+delta, 3)
    assert model.summary()["grid_status"] == status
    print("3-node near-collinear", delta, status, model.bulk(.5)["grid"]["phases"])

worst = {}
for row in csv.DictReader(open("demo/boundaries.csv")):
    model = Hull(float(row["chi"]), int(row["nodes"]))
    expected = model.summary()
    if expected["endpoint_error"] is not None:
        assert abs(expected["endpoint_error"] - float(row["endpoint_error"])) < 2e-14
        n = expected["nodes"]
        worst[n] = max(worst.get(n, 0), expected["endpoint_error"])
print("maximum binodal deviation", worst)

for x in (1e-300, .2, .49999999, math.nextafter(.5,0), .5, math.nextafter(.5,1), .8):
    rows = list(path(x, 1.8, 3.8, 5, 19))
    xx = mp.mpf(x)
    c = mp.log((1-xx)/xx)/(1-2*xx) if xx != .5 else 2
    s = 1/(2*xx*(1-xx))
    for row in rows:
        assert abs(row["coexistence_onset"]-float(c)) <= 2*math.ulp(float(c))
        assert abs(row["local_instability"]-float(s)) <= 2*math.ulp(float(s))
        if abs(x-.5) <= math.ulp(.5):
            assert row["local_instability"] == 2.0
        assert row["mass_residual"] < 1e-12 and row["gain"] >= 0
    print("path", x, rows[0]["coexistence_onset"], rows[0]["local_instability"])

with tempfile.TemporaryDirectory() as tmp:
    args = ["phase.py","study","--chi","1.8","2.5","--nodes","51","--bulk",".2",".14479410825606487","--out",tmp]
    subprocess.run([sys.executable,*args],check=True,capture_output=True)
    labels = {r["gain_precision"] for r in csv.DictReader(open(Path(tmp)/"queries.csv"))}
    assert labels == {"single","binary64","decimal74"}
    print("CSV precision labels", sorted(labels))

# Independent reference at x=1/2: each equally spaced grid has both reflected
# compositions. The absolute minimum of its node energies is a lower bound on
# every feasible chord; the symmetric minimizers attain it exactly.
c = 2.0000001
for n in (1001,3001,5001,10001,20001):
    cc = mp.mpf(c)
    center = free(mp.mpf(".5"),cc)
    i, node_min = min(((i,free(mp.mpf(i)/(n-1),cc)) for i in range(n//2+1)),
                      key=lambda pair:pair[1])
    reference = float(center-node_min)
    result = json.loads(subprocess.check_output([sys.executable,"phase.py","query",
        "--chi",str(c),"--nodes",str(n),"--bulk",".5"]))
    state = result["boundaries"]["grid_status"]
    expected = "resolved" if reference > 0 else "unresolved"
    assert state == expected and result["grid"]["phases"] == (2 if reference>0 else 1)
    assert math.isclose(result["grid"]["gain"],reference,rel_tol=5e-12)
    if reference > 0:
        assert abs(result["boundaries"]["grid_left"]-i/(n-1)) < 2e-16
        assert abs(result["boundaries"]["grid_right"]-(1-i/(n-1))) < 2e-16
    print("dense center, independent node minimum",n,state,i,reference,result["grid"]["gain"])

exact_three = 4*mp.log(2)
nearest = float(exact_three)
for chi,expected in [(nearest-1e-14,"unresolved"),(math.nextafter(nearest,0),"unresolved"),
                     (nearest,"unresolved_tie"),(math.nextafter(nearest,4),"resolved"),
                     (nearest+1e-14,"resolved")]:
    h = Hull(chi,3)
    direct_lift = float((mp.mpf(chi)-exact_three)/4)
    assert h.summary()["grid_status"] == expected
    assert h.bulk(.5)["grid"]["phases"] == (2 if expected == "resolved" else 1)
    if expected != "unresolved_tie":
        assert (direct_lift>0) == (expected=="resolved")
    print("3-node nearest-float test",chi,expected,"signed exact lift",direct_lift,
          "computed gain",h.bulk(.5)["grid"]["gain"])

with tempfile.TemporaryDirectory() as tmp:
    dst = Path(tmp)
    archive = Path("evidence/v3/current")
    subprocess.run([sys.executable,"phase.py","study","--out",tmp],check=True,capture_output=True)
    names = sorted(p.name for p in archive.iterdir())
    assert names == sorted(p.name for p in dst.iterdir())
    for name in names:
        rebuilt = (dst/name).read_bytes()
        assert rebuilt == (archive/name).read_bytes()
        print("current default export, byte match",name,hashlib.sha256(rebuilt).hexdigest()[:16])
    default_rows = list(csv.DictReader((dst/"queries.csv").open()))
    assert len(default_rows) == 108
    assert all(r["gain_precision"] in {"single","binary64","decimal74"} for r in default_rows)
    scan = subprocess.check_output([sys.executable,"path_scan.py","--bulk",".2"])
    assert scan == Path("evidence/v3/path.csv").read_bytes()
    print("path CLI, byte match",len(scan.splitlines())-1,"samples")
