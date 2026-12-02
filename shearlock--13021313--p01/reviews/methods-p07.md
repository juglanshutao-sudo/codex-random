# Independent methods review

Reviewed by P07, independent of the beam implementation, on 2026-12-01. Review target is f9e01e4f5c4550d5db1808f66a3643a218672deb. The beam solver, protocol, sweep configuration and results used in the check matched that revision.

**Method.** I independently derived a compliance oracle using the work done by a unit tip load. In each element the midpoint shear is constant and the bending moment sampled at the midpoint is the distance from that point to the tip. With full shear quadrature, the linear variation of rotation about its midpoint contributes an extra bending rigidity S h²/12. With midpoint quadrature that contribution is zero. Sum h/S + h (L−xmid)²/K across elements, using K=B for midpoint and K=B+S h²/12 for full. Divide by the continuum compliance L/S+L³/(3B). This calculation avoids the solver's stiffness matrix, interpolation rows and embedded prediction, so a common sign or formula mistake in the implementation can emerge. It assumes the specified tip force and uniform straight beam.

**Reproduction.** From the project directory, run:

```sh
python3 -B - <<'PY'
import csv
from fractions import Fraction as Q
worst = {}
with open("results/sweep.csv") as stream:
    for r in csv.DictReader(stream):
        n, s = int(r["elements"]), Q(r["slenderness"])
        h, B = Q(1, n), 1 / (12*s**3)
        S = Q(5, 6) / (2 * (1+Q(3, 10))*s)
        K = B if r["rule"] == "midpoint" else B + S*h*h/12
        c = sum(h/S + h*(1-(i+Q(1, 2))*h)**2/K for i in range(n))
        expected = c / (1/S + 1/(3*B))
        error = abs(float(expected) - float(r["ratio"]))
        worst[r["rule"]] = max(worst.get(r["rule"], 0), error)
print(worst)
PY
```

**Outcome.** Across 72 configurations, maximum absolute ratio errors were 1.3108e−11 (full) and 4.5305e−11 (midpoint), inside 1e−7. For L/t=100, N=1, the measured ratios were 0.000311903 and 0.75001950 respectively. This counterexample confirms the stated residual discretization error. The dimensionless normalization and independent force balance are appropriate for the fixed sweep.

**Action.** The V1 automated law check calls predictions returned by the same solver it checks. Preserve this independent summation, or another separate oracle, in future regressions. I accept the fixed-domain numerical method. Extrapolation to extreme slenderness requires the conditioning diagnostic raised by the independent reproduction reviewer. No physical-beam validation was performed.
