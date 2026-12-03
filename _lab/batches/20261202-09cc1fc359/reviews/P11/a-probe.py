"""Run with the reviewed project directory as the current working directory."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path.cwd()))
import nyquist

def seeded_static_axis(loop, low, high, count, response):
    anchors = {0., low, high}
    for pole in loop.poles:
        if pole.imag > 0:
            anchors.update(float(w) for w in (pole.imag, pole.imag-abs(pole.real),pole.imag+abs(pole.real))
                           if low < w < high)
    interior = np.geomspace(low, high, count-len(anchors)+2)[1:-1]
    grid = sorted(anchors.union(interior))
    assert len(grid)==count
    return [(w,response(1j*w)) for w in grid]

nyquist.adaptive_axis=seeded_static_axis
by=Counter()
for row in csv.DictReader(open("evidence/v1/trials.csv")):
    if row["method"] != "fixed" or int(row["budget"])!=48 or float(row["zeta"])>.01 or float(row["ratio"])<=1:
        continue
    loop=nyquist.Loop.build(json.loads(row["numerator"]),json.loads(row["denominator"]))
    result,_=nyquist.estimate(loop,float(row["gain"]),float(row["omega_min"]),float(row["radius"]),48,"adaptive")
    assert result["evaluations"] == 48
    by[nyquist.score(result,int(row["reference_z"]))]+=1
print("static pole anchors plus log grid, primary same 64 examples, 48 function evaluations:",dict(by))
