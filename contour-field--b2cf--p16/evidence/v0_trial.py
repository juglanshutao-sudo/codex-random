"""Frozen probe of the first risk: analytic cases on one quadratic parabola."""
import json
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import Edge

# u=2t-1, B(t)=(u,u²). For x=0, stationary u=0 or u²=y-1/2.
arc = Edge.quad(-1+1j, -1j, 1+1j)
cases = [(0j,0.), (.5j,.5), (1j,math.sqrt(.75)), (5j,math.sqrt(17)),
         (-1j,1.), (2+1j,1.)]
rows = []
for z, expected in cases:
    got = arc.distance(z)
    rows.append(dict(point=[z.real,z.imag], expected=expected, measured=got,
                     absolute_error=abs(got-expected)))
assert max(r['absolute_error'] for r in rows) < 1e-9
print(json.dumps(rows, indent=2))
