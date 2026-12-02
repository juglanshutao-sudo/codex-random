# P04 independent research review — Bracket Ledger

Reviewer `/root/ref_counter` · candidate V1 · source `ff11a0e3f2c51e5468513217d1b1058bab969dbf` · 2026-12-01 UTC. Clean personal copy from the provided immutable snapshot. CPython 3.12.14, Linux 6.18.64 x86_64, standard library.

**Verdict — registered saving supported. Revise the failed-callback behavior or its documentation.** The JSON conclusion label is `registered_pass: true`. The release verifier passed all 8 tests and reproduced 93 runs, 1,920 evaluated samples and zero invalid enclosures. There are 27 primary cases evaluated by each of 3 methods, plus 4 challenge cases evaluated by each method. Re-reading the per-run CSV gave 27/27 successes for hybrid and bisection, with median charged calls of 22 and 30 (26.67% saving). Pure secant has 12/27 width certificates and 15 stalled runs, giving a median score of 128 after the failure penalty.

**Independent flatness sweep.** On [0,1], f(x)=(x−2/7)^p, with the offset and powers computed in rational arithmetic before final conversion to binary64, bisection certified the width in 29 calls at each of p=1,3,5,11. Hybrid costs were respectively 30,50,52,55. Open secant stalled after 3 calls at p=1 and used all 128 calls at p=3,5,11. Every recorded interval that existed still enclosed the exact rational root. This narrows the claim to the registered family mixture.

**Medium severity, failed callbacks can discard the ledger.** A callback returning x−0.3 at both endpoints and raising RuntimeError on its first interior evaluation unwinds out of solve; the caller receives no accounting record and no previous enclosure. Published prose describes charged failed evaluations, yet the exception wrapper covers only ArithmeticError, ValueError and TypeError. Return evaluation_error for ordinary callback exceptions while preserving process-control exceptions, or define exactly which errors the contract records. Add a regression for endpoint and interior failures and inspect the persisted certificate and counter.

## Reproduction

Run in the candidate project directory `bracket-ledger--7ef6--p04`. I ran `python verify.py` and then this independent script with the project directory on `PYTHONPATH`.

```sh
PYTHONPATH=. python - <<'PYTHON'
from ledger import solve
from fractions import Fraction as F
import csv
from collections import Counter
from statistics import median
rows=list(csv.DictReader(open('evidence/runs.csv')))
print(Counter(r['group'] for r in rows),sum(int(r['calls']) for r in rows))
for method in ('hybrid','bisection','secant'):
 g=[r for r in rows if r['method']==method and r['group']=='primary']
 print(method,len(g),Counter(r['status'] for r in g),median(int(r['calls']) if r['status'] in ('width','exact') else 128 for r in g))
root=F(2,7)
for exp in (1,3,5,11):
 for method in ('bisection','hybrid','secant'):
  r=solve(lambda x:float((F(x)-root)**exp),0.,1.,method=method,tolerance=1e-8,budget=128)
  c=r['certificate']
  assert all(F(e['bracket']['lo'])<=root<=F(e['bracket']['hi']) for e in r['trace'] if e['bracket'])
  print(exp,method,r['status'],r['calls'],F(c['lo'])<=root<=F(c['hi']))
def callback(x):
 if x in (0.,1.): return x-.3
 raise RuntimeError('callback unavailable')
try:
 print('failed eval',solve(callback,0,1)['status'])
except Exception as e:
 print('raised',type(e).__name__,str(e))
PYTHON
```
