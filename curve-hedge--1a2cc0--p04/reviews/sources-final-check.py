"""Enumerate all slope-box vertices with one closing increment on each key interval."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()))
from envelope import envelope

doc=json.loads(Path('examples/covered.json').read_text())
for slope in (0, 7, 25, 35):
    positions=envelope(doc,slope)["positions"]
    errors=[]
    for p in positions.values():
        best=0.
        for cert in p["interval_certificates"]:
            widths=np.diff(cert["years"])*slope
            coeff=np.array(cert["sensitivity"])
            candidates=[]
            for free in range(len(widths)):
                fixed=[j for j in range(len(widths)) if j!=free]
                for signs in itertools.product((-1,1),repeat=len(fixed)):
                    inc=np.zeros(len(widths))
                    inc[fixed]=widths[fixed]*list(signs)
                    inc[free]=-sum(inc)
                    if abs(inc[free])<=widths[free]+1e-12:
                        candidates.append(float(np.dot(np.r_[0,np.cumsum(inc)],coeff)))
            best+=max(candidates)
        errors.append(abs(best-p["certified_abs_linear_pvbp"]))
    print("slope",slope,"key optimal abs PVbp",positions["key_rates"]["certified_abs_linear_pvbp"],"max vertex gap",max(errors))
