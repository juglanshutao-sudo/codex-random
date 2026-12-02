# Independent method and implementation review

Reviewer /root/narration, 2026-12-01. Revision `84a4301acddc0947dd3a1739c2acee1bf60b68c9`, project `braess-court--4e0021--p02`. I did not implement this project. Local Linux, CPython 3.12.14, SciPy 1.17.0 and NumPy 2.3.5.

```sh
mkdir -p /tmp/narration-method-84a/braess-court--4e0021--p02
git archive 84a4301acddc0947dd3a1739c2acee1bf60b68c9:braess-court--4e0021--p02 | tar -x -C /tmp/narration-method-84a/braess-court--4e0021--p02
cd /tmp/narration-method-84a/braess-court--4e0021--p02
python -m unittest -v
```

I examined the exact active-set solver, the positive-flow/unused-route conditions, and the normalized diamond oracle. The incidence Hessian is positive semidefinite. A singular stationary support possesses a zero-curvature, sum-zero direction, and one may move along it until a used path reaches zero. Enumerating smaller supports can therefore recover a certificate. The marginal-cost factor of two is applied only to slope. The reported social cost uses actual rather than marginal latencies. Reviewed source artifacts were court.py, lab.py, both fixtures and protocol.md. The protocol's H1 and H4 target the exact quantities computed.

All 12 product tests passed. `python lab.py sweep --csv > /tmp/narration-method-84a/sweep.csv` followed by `cmp evidence/sweep.csv /tmp/narration-method-84a/sweep.csv` produced byte-identical 312-row data.

I independently minimized both convex potentials via SLSQP on 80 seeded asymmetric networks, including a cycle, a direct route, two cross-links, and zero coefficients. Both before/after phases yielded 320 objective comparisons. The largest absolute discrepancy was 9.93e-13. In 53 comparisons at least one unused route tied the cheapest. Comparing objective values permits multiple valid optimal flows. No methodological blocker. The additional topology is still small, and floating-point crosschecks do not prove performance on every possible input. Preserve this check when changing the solver. Distribution note: README identifies original material, but this revision carries no project-level permission for outside educators to redistribute it. An explicit grant would resolve the reuse ambiguity.

## Independent check

Save the following as `/tmp/narration-method-84a/check-brae.py` and execute with Python after the indicated reproduction commands.

```python
import itertools, random, pathlib, sys, collections, csv, gzip
import numpy as np
from scipy.optimize import minimize
root = pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(next(root.glob('braess-court*'))))
from court import compare
rng=random.Random(710)
edges=[('s','a'),('a','t'),('s','b'),('b','t'),('a','b'),('b','a'),('s','t')]
routes=[(0,1),(2,3),(0,4,3),(2,5,1),(6,)]
worst=0; samples=0; ties=0
for k in range(80):
    coeff=np.array([[rng.randrange(4),rng.randrange(4)] for e in edges])
    demand=rng.randrange(1,6)
    doc={'source':'s','sink':'t','shortcut':'4','demand':demand,'edges':[{'id':str(i),'from':u,'to':v,'base':int(b),'slope':int(a)} for i,((u,v),(b,a)) in enumerate(zip(edges,coeff))]}
    out=compare(doc)
    for phase in ['before','after']:
        r=[z for z in routes if phase=='after' or 4 not in z]
        inc=np.array([[int(i in z) for z in r] for i in range(len(edges))])
        b,a=coeff.T
        for label, fac in [('wardrop',.5),('optimal',1.)]:
            def potential(x):
                q=inc@x
                return b@q+fac*a@(q*q)
            def grad(x):
                return inc.T@(b+2*fac*a*(inc@x))
            ans=minimize(potential,[demand/len(r)]*len(r),jac=grad,bounds=[(0,demand)]*len(r),constraints=[dict(type='eq',fun=lambda x: x.sum()-demand,jac=lambda x: np.ones(len(x)))],method='SLSQP',options={'ftol':1e-12})
            assert ans.success, ans.message
            q=np.array([float(out[phase][label]['edge_flows'].get(str(i),0)) for i in range(len(edges))])
            delta=abs(b@q+fac*a@(q*q)-ans.fun)
            worst=max(worst,delta); samples+=1
            ties+=int(len([y for y in out[phase][label]['routes'] if not y['gap_to_minimum']])>len([y for y in out[phase][label]['routes'] if y['flow']]))
assert worst<1e-8
print('Independent convex objectives',samples,'largest discrepancy',worst,'degenerate alternatives',ties)
```
