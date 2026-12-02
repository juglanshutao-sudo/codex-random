# P04 · Final independent research acceptance

Reviewer `/root/ref_method`, 2026-12-02 UTC. Linux x86_64, CPython 3.12.14. Release under review `18465a20d6c38eed9e7b9ea2892bb4acf0b37cb4`, including V2 corrections and V3 supplemental evidence. Prior reports consulted in this project were `reviews/v1-literature.md`, `reviews/v1-method.md` and `reviews/v1-counter.md`.

**Acceptance.** Accept the signed-bracket comparison, post-review failure accounting and multiplicity sweep. The public verifier passed ten tests and reproduced the 93 historical runs and 1,920 calls. In nine additional error-path cases across the three methods, an ordinary callback exception on call one, two or three gave the correct count and exception type. Each third-call failure retained its established certificate. KeyboardInterrupt propagated on all three methods.

**Review dispositions.** Ordinary callback failures cited by the counterexample and method reviewers now return a ledger; the two endpoints' signs still condition its validity. The literature and method concerns about family sensitivity are addressed with five powers, nine asymmetric root locations, and three tolerances on a unit-width starting interval. Reexecuting all 270 solver runs against exact rational roots verified call totals, each interval and midpoint radius, and all final widths (10,289 calls). Median bisection-minus-hybrid savings by power 1,3,5,7,9 were −1, −22, −23, −23, −23. This bounds interpretation of the registered 26.7% saving. A performance comparison against Brent's method and nonpolynomial curvature sweeps remain outside the study.

**Commands run.** From the frozen release project directory, run `PYTHONDONTWRITEBYTECODE=1 python verify.py`. The independent acceptance check follows.

```sh
python -B - <<'PY'
from ledger import solve
from fractions import Fraction as F
from statistics import median
from collections import defaultdict
import csv
for m in ('hybrid','bisection','secant'):
    for index in (1,2,3):
        calls=[]
        def f(x):
            calls.append(x)
            if len(calls)==index: raise RuntimeError('sensor')
            return x-.4
        r=solve(f,0,1,method=m)
        assert r['status']=='evaluation_error' and r['calls']==index and r['trace'][-1]['error_type']=='RuntimeError'
        if index==3: assert r['certificate']==r['trace'][1]['bracket']
    try: solve(lambda x:(_ for _ in ()).throw(KeyboardInterrupt()),0,1,method=m)
    except KeyboardInterrupt: pass
    else: raise AssertionError(m)
d=defaultdict(list); events=0
for r in csv.DictReader(open('evidence/sensitivity.csv')):
    p,q,t=int(r['power']),F(r['root']),float(r['tolerance'])
    for m in ('bisection','hybrid'):
        calls=[]
        def f(x): calls.append(x); return float((F(x)-q)**p)
        out=solve(f,0,1,method=m,tolerance=t)
        assert len(calls)==int(r[m+'_calls']); events+=len(calls)
        for e in out['trace']:
            b=e['bracket']
            if b:
                assert F(b['lo'])<=q<=F(b['hi'])
                assert abs(F(b['midpoint'])-q)<=F(b['radius'])
        assert F(b['hi'])-F(b['lo'])<=F(t)
    d[p].append(int(r['bisection_calls'])-int(r['hybrid_calls']))
print('events, median savings',events,[(p,median(v)) for p,v in d.items()])
PY
```
