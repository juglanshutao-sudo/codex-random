"""Recompute Ledalite 251602SN-12EO zonal flux with an independent full-sphere midpoint grid."""
import argparse
from bisect import bisect_right
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

PIN = "2c3673448da8257edebeaf72ca6547e684ac7129ec2b0135e01c6347ec7b7205"
CLI = Path(__file__).resolve().parents[1] / "lumen_rake.py"


def sample_reference(raw, vertical_step, horizontal_step):
    # Read exactly the unmodified public test 2100101. Dimensions and measurement
    # ordering are pinned here independently of the production parser.
    data = list(map(float, raw.decode("ascii").split("TILT=NONE")[1].split()))
    assert data[:7] == [2,2900,1,73,5,1,1] and data[10:12] == [1,1]
    v, h = data[13:86], data[86:91]
    assert v == [i * 2.5 for i in range(73)] and h == [0,22.5,45,67.5,90]
    rows = [data[91+73*j:91+73*(j+1)] for j in range(5)]
    assert len(data) == 456
    zones = [0.] * 6
    for i in range(round(180/vertical_step)):
        theta = (i+0.5)*vertical_step
        a = bisect_right(v,theta)-1
        t = (theta-v[a]) / (v[a+1]-v[a])
        polar = [(1-t)*row[a]+t*row[a+1] for row in rows]
        values = []
        for j in range(round(360/horizontal_step)):
            phi = ((j+0.5)*horizontal_step) % 180
            if phi > 90:
                phi = 180-phi
            b = bisect_right(h,phi)-1
            u = (phi-h[b]) / (h[b+1]-h[b])
            values.append((1-u)*polar[b]+u*polar[b+1])
        domega = math.sin(math.radians(theta))*math.radians(vertical_step)*math.radians(horizontal_step)
        zones[int(theta//30)] += math.fsum(values)*domega
    return zones


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    args = parser.parse_args()
    raw = args.fixture.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        parser.error("expected the pinned Radiance examp1.ies SHA-256")
    result = json.loads(subprocess.check_output([sys.executable, CLI, args.fixture, "--format", "json",
                                                "--zones", "0,30,60,90,120,150,180"]))
    exact = [zone['flux_lm'] for zone in result['zones']]
    grids = []
    for dv, dh in [(0.5, 5), (0.25, 2.5), (0.125, 1.25)]:
        reference = sample_reference(raw,dv,dh)
        grids.append({"vertical_step_deg":dv, "horizontal_step_deg":dh, "flux_by_zone_lm":reference,
                      "total_lm":sum(reference),
                      "largest_zone_difference_lm":max(abs(a-b) for a,b in zip(reference, exact))})
    print(json.dumps({"fixture":"Ledalite 251602SN-12EO", "test":"2100101", "sha256":PIN,
                      "cuts_deg":list(range(0,181,30)), "ledger_zones_lm":exact,
                      "total_flux_lm":result["total_flux_lm"], "midpoint_grids":grids}, indent=2))
    if grids[-1]['largest_zone_difference_lm'] >= 0.02:
        raise SystemExit("real-fixture reference discrepancy exceeds 0.02 lm per zone")


if __name__ == "__main__":
    main()
