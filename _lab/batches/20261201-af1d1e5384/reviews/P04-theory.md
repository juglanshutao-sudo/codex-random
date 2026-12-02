# Interface Ledger · independent scientific review A

Reviewer `/root/research_theory` checked the falsifiable design, information supplied to each arm, novelty, limits, references and reproducibility. Immutable tree **eee5a79a3102af004794bc575ba28c73ce59f3fa**, project `interface-ledger--af1d--p04`. Extracted using `git archive <hash> <project> | tar -x -C /tmp/af-theory-reviews`. CPython 3.12.14, Linux 6.18.64 x86_64.

**All four locked conditions are supported on the stated profiles. The headline needs an alignment boundary, and the public integrator needs a finite-precision guard or domain qualification.** The comparison charges every true callback, including the adaptive controller's coarse evaluations, and its reference integral includes the jump only on the true right interval. The public QuadGK example does report 705 evaluations before supplying a step breakpoint, 30 after. Breakpoint subdivision is established. The experiment contributes the fixed-call allocation comparison and deliberately incorrect hints. [QuadGK worked example](https://juliamath.github.io/QuadGK.jl/stable/quadgk-examples/#Integrands-with-singularities-and-discontinuities)

From the extracted directory I ran:

```sh
python -B -m unittest -q
python -B ledger.py run --out /tmp/af-theory-replay04
diff -qr evidence /tmp/af-theory-replay04
```

Nine tests passed. The sweep reported 1,248 primary and 624 sensitivity rows. The evidence directories compared equal.

## Two boundary checks

The 603× ratio compares both allocation and breakpoint knowledge. At 140 evaluations, the uniform arm has 70 two-node panels and can gain the same breakpoint information accidentally. I moved each center to the nearest uniform panel edge, holding the 26 center bins, three powers, callback budget and jump amplitude fixed. This is an exploratory challenge, outside the locked result.

```python
import math
from statistics import median
from ledger import evaluate
from quadrature import METHODS, gl2

locked = [(i+.37)/32 for i in range(3,29)]
for name,cs in [("locked",locked),("edge",[round(70*c)/70 for c in locked]),("midpoint",[.5])]:
    rows = [[evaluate(c,p,140,0,m)[0]["error"] for m in METHODS]
            for c in cs for p in (.25,.5,1.5)]
    med = [median(x) for x in zip(*rows)]
    print(name,len(rows),sum(r[3]<r[0] for r in rows),med,med[0]/med[3])
lo = math.nextafter(1.0,0.0)
points = []
gl2(lambda x: points.append(x) or 0,lo,1.)
print(lo,points)
```

The registered grid yielded 78/78 wins and a median uniform-to-aligned-adaptive gain of 602.701876. On the alternative grid it remained 78/78 and fell to 11.512610. The uniform and aligned-uniform median errors became identical, 2.4899924e−5. At the center 0.5, adaptive already has the correct breakpoint and the two adaptive arms tie for each power. In the README, qualify the size of the aggregate gain by how close true breaks lie to pre-existing boundaries. Keep the added grid distinct from the registered verdict.

For the legal binary64 hint 0.9999999999999999 there is no representable point strictly between that hint and 1. The direct `gl2` probe returned `[1.0, 1.0]`. An aligned panel from that hint to 1 consequently fails its advertised two-interior-node property, even though consumption of budget still advances. This lies outside the fixed grid. Either reject an unresolved panel with a clear CLI diagnostic or document and enforce a suitable representability restriction. Retest the closest-to-one case, ordinary control citations, and the complete registered sweep against archived output.
