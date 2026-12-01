# P01 reproduction and counterexamples — 9339642

Independent reviewer /root/p12, 2026-12-01 UTC, Linux CPython 3.12.14. Copied the frozen sumledger--fe49a5ab--p01 directory to a fresh scratch directory. From its copy:

```sh
python -B -m unittest -v
python -B sumledger.py run /tmp/fe49-p12review/sumfresh
cmp evidence/trials.csv /tmp/fe49-p12review/sumfresh/trials.csv
cmp evidence/summary.json /tmp/fe49-p12review/sumfresh/summary.json
sha256sum evidence/trials.csv evidence/summary.json
```

7/7 tests passed; both comparisons exited 0. SHA-256: trials 5ba83d8276d492a0e48b2d00de1625602b49991355f0c87f181a586fecd8e0e4; summary 8df1c29dca98305623c4648c75b760685321d953dd11278da5751c75a62d1dff. Registered H1 36 versus 2 correct; H2 0 versus 0; H3 0 differences among 1,800 comparisons.

Independent truth check for all 2,700 rows: derived the five exact unscaled integers analytically (sandwich 32, positive 32*(2**54+2), zero 0, nested 1, integer 96). For each nonzero absolute integer n dropped k=max(0,n.bit_length()-53) low bits; rounded the quotient up iff 2*remainder > 2**k or on a tie with odd quotient. Used math.ldexp on the rounded integer and k+scale. All stored rounded_hex values agreed. This avoids Fraction-to-float as an independent check.

```sh
python -B - <<'PY'
from itertools import permutations
from collections import Counter
from sumledger import METHODS
a = (2**110,2**54,1,-2**110,-2**54)
for name,fn in METHODS.items():
    print(name,Counter(fn(list(map(float,p))) for p in permutations(a)))
PY
```

Nested exhaustive correctness out of 120 distinct orders: sequential 16, pairwise 24, Kahan 16, Neumaier 56, fsum 120. Neumaier returned 0 on the other 64 while exact sum is 1. This confirms a stronger finite counterexample to a universal one-correction claim but does not refute H1's restricted sandwich claim. Improvement for P01 owner: ship this tractable exhaustive control separately from the prespecified 36-order study, with its distinct denominator. Scope-bounded reproduction passes.
