# P04 · Independent methods review

Reviewer `/root/ref_method` | V1 snapshot `ff11a0e3f2c51e5468513217d1b1058bab969dbf` | 2026-12-01 UTC | Linux x86_64, CPython 3.12.14, binary64, standard library. Reviewed frozen `bracket-ledger--7ef6--p04` without author involvement.

**Verdict. Pass the fixed-suite comparison, revise the callback-failure contract before release.** The 27 primary crossings produced median actual bisection/hybrid calls 30/22, and maximum 37/40. The pure-secant median actual cost was 9, maximum 10, with 12 width successes and 15 stalls. Its reported primary median score of 128 is the declared penalty for failure to certify. Upholding a common full-width condition is a fair comparison for certified intervals. It cannot establish that pure secant is slow at point estimation.

**Callback failure.** The solver counts a trial before invocation, but `ledger.solve` catches only `ArithmeticError`, `TypeError` and `ValueError`. A regular `RuntimeError` at the first interior point escapes with no call count, last certificate or ledger. This contradicts the broad published claim about counting failed evaluations. My runtime example below reached three calls at [0.0, 1.0, 0.4], with an already established sign bracket. Either record ordinary callback failures and retain the enclosure, or narrow and test the documented interface.

**Commands.** From the frozen project, `PYTHONDONTWRITEBYTECODE=1 python verify.py` passed eight tests and reproduced 93 runs and 1,920 samples. I checked the actual-versus-penalized counts in `evidence/runs.csv`, read the secant history and passive bracket update, endpoint handling, exact width comparisons and Decimal-reference audits. Additional tests used exactly representable interval endpoints and exact rational numerator signs:

```sh
python -B - <<'PY'
from fractions import Fraction as Q
from statistics import median
from ledger import solve
for power in (1,3,5,7):
    costs=[]
    for a in range(1,20):
        truth=Q(a,21)
        pair=[]
        for method in ('bisection','hybrid'):
            calls=[]
            def f(x):
                calls.append(x)
                return float((Q(x)-truth)**power)
            r=solve(f,0,1,method=method)
            assert r['calls']==len(calls) and r['status'] in ('width','exact')
            assert all(not e['bracket'] or Q(e['bracket']['lo'])<=truth<=Q(e['bracket']['hi'])
                       for e in r['trace'])
            pair.append(r['calls'])
        costs.append(pair)
    print(power,[median(v) for v in zip(*costs)])
calls=[]
def failing(x):
    calls.append(x)
    if 0<x<1: raise RuntimeError('signal unavailable')
    return x-.4
try: print(solve(failing,0,1))
except RuntimeError as e: print(type(e).__name__,str(e),calls)
PY
```

**Outcomes and depth gap.** Across the 19 rational root locations for each power, all 152 returned runs maintained enclosure and reached the requested width/exact status. For powers 1, 3, 5, 7 the bisection/hybrid median call pairs were respectively 29/29, 29/50, 29/52 and 29/53. The published median saving is sensitive to root multiplicity and family weights. The original 27 rows are three geometries with repeated translations and scalings, all under one absolute tolerance. A deeper comparison would include several continuous simple-root geometries with controllable local curvature, normalize width as well as reporting absolute tolerance, and evaluate an established safeguarded solver under the same certificate observer.
