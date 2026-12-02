# P01 · final independent methods review

**Decision: approved in the stated scope.** Independent reviewer `/root/review_method`. Reviewed implementation revision `92653a80161ed06399c5c1274def445798763f4f`, batch 20261201-003cd6c1. The reviewer wrote only independent audit material. The runtime was Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8.

**V2 boundary fix.** The direct classical LF stencil preserves a homogeneous state and gives expected adjacent averages at the stationary jump at normal and subnormal Courant numbers down to the minimum positive IEEE binary64 value. A physically nonzero boundary jump whose flux is outside binary64 raises a documented value error.

**V3 numerical audit.** I evaluated a separate two-neighbor stencil using the factored flux difference, a unit-cell initial occupancy formula, and independently constructed the 60 combinations of cuts and displacements from the archived keys. Every event count agrees, all integrated errors agree within 1.84e−16, and the largest ratio difference is 1.69e−14. This confirms the earlier sparse-event concern has been quantitatively addressed. The 1.25 threshold applies to aligned jumps split every macrostep. Numerical behavior is specific to the traffic flux, event schedules, grids, time horizon, and fixed boundaries studied.

## Reproduction and package checks

I ran `python -B -m unittest -q` in the project directory; 6 test groups passed. For the extended experiment the following commands reproduced the archived data byte for byte. The comparison exited 0 with empty output.

```sh
python -B cadence.py --out /tmp/r003-method/cadence.csv
cmp evidence/cadence.csv /tmp/r003-method/cadence.csv
```

```text
60 comparisons; 1.000891 to 2.020281
```

## Independent executable oracle

From the project directory save this script as `/tmp/check_final.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check_final.py`. Expected outcomes are the archived metrics quoted above, witness consistency, and zero decision discrepancies within stated numerical precision.

```python
from csv import DictReader
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path.cwd()))
from solver import step

def integration(n,shift,stride):
    nmacro=n//5
    j=np.arange(n)-n//2
    initial=.75-.5*np.clip(shift-j,0,1)
    u=initial
    cuts=0
    for t in range(nmacro):
        cut=stride and (t==0 if stride=='first' else t%stride==0)
        cuts+=int(bool(cut))
        for lam in ([.0005,.4995] if cut else [.5]):
            a=np.r_[.25,u[:-1]]; b=np.r_[u[1:],.75]
            u=.5*(a+b)-.5*lam*(b-a)*(1-a-b)
    return 2/n*np.sum(abs(u-initial)),cuts
res=[];rat=[]; bad=0
with Path('evidence/cadence.csv').open() as f:
    for r in DictReader(f):
        n=int(r['n']); shift=float(r['origin_cell_fraction']); freq=r['cadence']
        a,_=integration(n,shift,0); b,c=integration(n,shift,(freq if freq=='first' else int(freq)))
        res.extend((abs(a-float(r['unsplit_l1'])),abs(b-float(r['split_l1']))))
        rat.append(abs(b/a-float(r['ratio'])));bad+=c!=int(r['cuts'])
print('cadence rows',len(rat),'cut errors',bad,'max E1 delta',max(res),'max ratio delta',max(rat))
for lam in (1e-308,1e-309,5e-324):
    outputs=[step([.25,.25,.75,.75],.25,.75,lam,'classical_lf'),step([.375]*3,.375,.375,lam,'classical_lf')]
    assert outputs==[([.25,.5,.5,.75],.1875,.1875),([.375]*3,.234375,.234375)]
    print('subnormal',lam,'step/fluxes OK')
try: step([.75],.25,.75,5e-324,'classical_lf')
except ValueError as exc: print('unrepresentable boundary:',exc)
else: raise AssertionError('missing range error')
```

Observed output, exit 0.

```text
cadence rows 60 cut errors 0 max E1 delta 1.8388068845354155e-16 max ratio delta 1.687538997430238e-14
subnormal 1e-308 step/fluxes OK
subnormal 1e-309 step/fluxes OK
subnormal 5e-324 step/fluxes OK
unrepresentable boundary: classical LF boundary flux exceeds floating-point range
```

Reviewed file SHA-256.

```text
11d4388af8a523de5e396279cb5f84196a4d1ea88c9df39cdee9dcdcf65f3c5a  solver.py
c5f52955ef22a3ef51fd930d2491dc64024b0dea6c1d4640cb5252e005a81a64  cadence.py
7b922a401052028424ba7136fdd7ccb4d5e113bdf2a789e9a94102e4f297d0ae  evidence/cadence.csv
```
