"""Mirror a near-boundary Lorentzian. mpmath is for this independent check only."""
import math
import sys
from pathlib import Path
from mpmath import mp
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from ledger import Case, Grid, sample_grid
mp.dps = 85
w = 1e-15
for c in (2**-50, 1 - 2**-50):
    ref = mp.atan(mp.mpf(c)/mp.mpf(w)) + mp.atan((1-mp.mpf(c))/mp.mpf(w))
    case = Case('peak', center=c, width=w)
    grid = Grid(levels=12, budget=20000)
    final = sample_grid(case,grid,'distance',{})[0][-1]
    count = final['half_intervals']
    terms = []
    for k in range(-count,count+1):
        t = grid.cutoff*k/count
        q = math.exp(-abs(math.pi*math.sinh(t)))
        d = q/(1+q)
        offset = d-c if k < 0 else (1-c)-d
        weight = math.pi*math.cosh(t)*d*(1-d)
        terms.append(weight*w/(offset*offset+w*w) * (0.5 if abs(k)==count else 1))
    stable = math.fsum(terms)*grid.cutoff/count
    print("center", c, "reference(85 dps)",mp.nstr(ref,32),"calls",final['calls'],
          "estimate",final['estimate'],"abs_error",final['abs_error'],
          "corrected_offset_estimate",stable,"corrected_abs_error",float(abs(stable-ref)))
