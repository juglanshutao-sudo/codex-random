"""Reproduce core calibration and small adversarial cases."""
from pathlib import Path
import csv
import json
import math

from core import match, pattern

base = Path(__file__).resolve().parent
wl = 1.540598
rows = list(csv.DictReader((base/"examples/silicon-peaks.csv").read_text().splitlines()))
obs = [float(r["two_theta"]) for r in rows]
lines = pattern(base/"examples/silicon-25C.cif", wl, 20, 90, .05)
angles = [p.angle for p in lines]
selected, _ = match(obs, angles, .01)
assert len(selected) == len(obs) == len(lines)
result = []
for i, hkl in enumerate([(1,1,1),(2,2,0),(3,1,1),(4,0,0),(3,3,1),(4,2,2)]):
    bragg = 2 * math.degrees(math.asin(wl*math.sqrt(sum(v*v for v in hkl))/(2*5.43088)))
    line = lines[selected[i]]
    assert hkl == line.families[0][0] and abs(bragg-line.angle) < 1e-9
    result.append(dict(hkl=hkl,nbs=obs[i],calc=line.angle,delta=obs[i]-line.angle,
                       independent_bragg=bragg, intensity=line.intensity))
assert sorted(range(3), key=lambda i: lines[i].intensity, reverse=True) == [0,1,2]
assert not any(abs(p.angle - 2*math.degrees(math.asin(wl/5.43088))) < .1 for p in lines)
assert len(match([30.], [29.95,30.03], .1)[0]) == 1
assert match([30.,30.09], [29.91,30.02], .1)[0] == {0:0,1:1}
damaged = sorted(obs[1:] + [33.])
counts = {tol:len(match(damaged,angles,tol)[0]) for tol in (.0001,.01,.2)}
assert counts[.01] == 5
print(json.dumps(dict(standard="NBS Monograph 25-13 printed p.35",wavelength=wl,
                      fixed_offset=0, rows=result,missing_111_extra_33=counts,
                      competition=match([30.],[29.95,30.03],.1),
                      overlap_two_phases=[match([30.],[k],.1)[0] for k in (29.95,30.03)]),
                 indent=2))
