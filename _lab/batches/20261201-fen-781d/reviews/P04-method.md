# P04 · Method and implementation review

Reviewer `/root/p09`, independent of P04 implementation. Reviewed V1 at `4941a230143e32ddcd4316ed6702da0417ae6750` in CPython 3.12.14. Inspected `urn.py`, `collision.py`, the protocol, tests, README, and recorded curves. The descending update counts insertions into k positions, so each positive category contributes at most once per ordered distinct draw. Normalization preserves exact rational mass, including zeros. The integer cumulative sampler assigns consecutive half-open intervals of the correct length. Censoring at n=60 is consistent with the reported S(n).

Commands run in the reviewed directory:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -q
PYTHONDONTWRITEBYTECODE=1 python3 collision.py sweep --out /tmp/fen-p09-review-p04
cmp evidence/curves.csv /tmp/fen-p09-review-p04/curves.csv
cmp evidence/summary.csv /tmp/fen-p09-review-p04/summary.csv
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
from fractions import Fraction
from itertools import permutations, product
from math import prod
from urn import Urn
checks = 0
for w in product((0, 1, 2, 4), repeat=4):
    if not sum(w):
        continue
    for n, value in enumerate(Urn(w).exact(6)):
        expected = sum(prod(Fraction(w[i], sum(w)) for i in a)
                       for a in permutations(range(4), n))
        assert expected == value
        checks += 1
print(checks)
PY
```

Seven bundled tests passed. Both replayed CSV files matched their stored bytes (1,281 draw-level records). The independent ordered-permutation oracle checked 1,785 rational values across 255 distributions through draw six, including empty support tails, exact first-collision boundaries and zero weights. Equal q₂ for (4,4,1) and (5,2,2) genuinely permits different S(3). The 21-way DKW union bound does not require independence between the curves; its probability interpretation assumes independent trials within a curve. The three fixed seeds give repeatable pseudo-random checks.

**Verdict: pass for finite independent with-replacement draws, n ≤ 60 in the reported sweep.** No blocking methodological or implementation defect found in the checked scope. The coincidence measure is the untruncated probability of zero Poisson pairs. Conclusions about a universal 0.02 error guarantee or fitted human populations would require other evidence. No changes made to reviewed code.
