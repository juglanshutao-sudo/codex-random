# Shocklane · independent methods and implementation review

Reviewer `/root/review_method`, batch 20261201-003cd6c1. Reviewed V1 code/data bytes listed below, including the registered first update and terminal comparisons. Reviewer did not edit project artifacts.

**Method.** For scalar concave flux, Godunov's increasing-state branch minimizes f over the interval and its decreasing-state branch maximizes f over the interval. I implemented these extrema from the endpoints and a possibly enclosed sonic point, independently of the project's demand/supply flux. For classical LF I used its explicit two-neighbor stencil. For fixed Rusanov I used the central gradient plus a discrete Laplacian. I integrated the exact weak solution over physical cells independently. At the stationary aligned jump equal endpoint fluxes cancel in the LF gradient, so the first-step front cells become 0.5 for every positive time step tested. For Godunov all face fluxes are 0.1875 and for fixed Rusanov only the interface contributes the extra diffusive flux.

**Result.** Across the three grids, four initial states, three schemes and four clocks the independent implementation agrees with the 144 terminal integrated errors to at most 1.39e−16. The registered factor greater than 1.25 is corroborated for every-step logging.

**Actionable secondary test.** Keep T, grid, ε and initial state fixed. Change only event frequency. A single split on the first macrostep produces final-error ratios 1.082, 1.057 and 1.048. Splitting every fourth step produces 1.218, 1.186 and 1.215. All six fall below 1.25. The contrast isolates a finite effect of event frequency that the registered every-step protocol does not measure. The classical flux analyzed by Droniou depends on dt; a passive recorder and a clock that forces extra solver updates therefore have different implications. An event-stride table with absolute event counts, controls and a figure would address the practical output-cadence gap.

**Scope.** Registered experiment passes the method audit. The diagnostic ratios depend on the position of the first event, finite mesh, chosen flux and fixed terminal time. This deterministic calculation cannot establish performance on road measurements or under a general event process.

## Audited bytes

Project-local inputs and implementation. Linux x86_64, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0.

```text
9524fea663e136a4e040047b3fe54afea386b8a21d9174bc45e2f81231429d37  solver.py
9496efa872c50721f08e229525b165aac55f2bc013fb214ace27cf3ff85f65d5  study.py
28bf4dbe1ff5eb3e2fa97ae01dee644f27dd18ddbeee622a16e8906fa6b539a5  evidence/preregistration.md
1447d742a37cb970024ec51f8a51e87759ce3d4e7e9d7ee2f3ccdc1c0f4069c0  README.md
432b08cffe62bf5324ca6c11f681bd858e63da7531c9879908ab855baf1c7aa8  results/endpoints.csv
045178c571dd29b70f00ae9f2ad6167b6f0a94216f55d33b45d092afca45ec97  results/first-step.csv
4d50be9d91686fd7de3645377c3af896c6fdcd5fa3dc25b289d15d9b184fdb7d  results/ratios.csv
```

## Independent check

From the project directory save the following block as `/tmp/check.py` and run `OPENBLAS_NUM_THREADS=1 python -B /tmp/check.py`. This reviewer generated this check independently of the author. The code block is included so the audit survives cleanup of temporary files.

```python
from csv import DictReader
from pathlib import Path
import numpy as np
F=lambda a:a*(1-a)
cases={'standing':(.25,.75),'leftgoing':(.35,.85),'rightgoing':(.15,.65),'flat':(.375,.375)}
def reference(n,l,r,t,origin):
    h=2/n
    x=-1+h*np.arange(n)
    # Direct occupancy lengths on physical coordinates.
    return r+(l-r)*np.clip((origin+(1-l-r)*t-x)/h,0,1)
def compute(n,l,r,scheme,phase=None,stride=1,origin=0):
    h=2/n
    u=reference(n,l,r,0,origin)
    for k in range(n//5):
        for lam in ([.5] if phase is None or k%stride else [.5*phase,.5*(1-phase)]):
            v=np.r_[l,u,r]
            a,b=v[:-2],v[2:]
            if scheme=='classical_lf': u=.5*(a+b)-.5*lam*(F(b)-F(a))
            elif scheme=='fixed_rusanov': u=u+.5*lam*((a-u)+(b-u)-(F(b)-F(a)))
            else:
                left,right=v[:-1],v[1:]
                lo,hi=np.minimum(F(left),F(right)),np.maximum(F(left),F(right))
                hi=np.where((right<=.5)&(.5<=left),.25,hi)
                flux=np.where(left<=right,lo,hi)
                u=u-lam*np.diff(flux)
    return np.sum(abs(u-reference(n,l,r,.2,origin)))*h
errors=[]
with Path('results/endpoints.csv').open() as f:
    for row in DictReader(f):
        phase={'near':.001,'half':.5}.get(row['schedule'])
        out=compute(int(row['n']),*cases[row['case']],row['scheme'],phase)
        errors.append(abs(out-float(row['l1'])))
print('independent endpoint rows',len(errors),'max absolute E1 discrepancy',max(errors))
for n in [100,200,400]:
    a=compute(n,.25,.75,'classical_lf')
    print('grid',n,'single split / unsplit',compute(n,.25,.75,'classical_lf',.001,n//5)/a,
          'every fourth',compute(n,.25,.75,'classical_lf',.001,4)/a,
          'every step',compute(n,.25,.75,'classical_lf',.001)/a)
```

Observed standard output, exit 0.

```text
independent endpoint rows 144 max absolute E1 discrepancy 1.3877787807814457e-16
grid 100 single split / unsplit 1.0815831172024917 every fourth 1.2180178712302554 every step 1.6326155320163485
grid 200 single split / unsplit 1.057131227655582 every fourth 1.1864607609576858 every step 1.7368800750035962
grid 400 single split / unsplit 1.0478024883971977 every fourth 1.2154112656347849 every step 1.8651573947849645
```
