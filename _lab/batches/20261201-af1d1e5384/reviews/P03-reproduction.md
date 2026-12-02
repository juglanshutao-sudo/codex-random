# P03 independent reproduction · Horner Witness

Reviewer C (`/root/research_reproduce`), independent reproduction and counterexamples. Frozen commit `9aeff9f25ea9baa25310fc04d1465ea2cb5446dc`. Environment was CPython 3.12.14, Linux 6.18.64, x86_64, glibc 2.41. The optional scientific libraries were SciPy 1.17.0, Matplotlib 3.10.8 and mpmath 1.3.0. I extracted the tracked project from the stated commit into a separate temporary directory and ran the commands below there.

```sh
mkdir -p /tmp/af-researcher-c
git archive 9aeff9f25ea9baa25310fc04d1465ea2cb5446dc horner-witness--af1d--p03 | tar -x -C /tmp/af-researcher-c
cd /tmp/af-researcher-c/horner-witness--af1d--p03
```

## Full replay

```sh
python3 -B -m unittest -v
python3 -B witness.py sweep --out /tmp/af-researcher-c/p03-out
for f in cases.csv summary.json report.md; do cmp "evidence/$f" "/tmp/af-researcher-c/p03-out/$f" || exit 1; done
python3 -B witness.py trace main-n10-plus-m23-k12 > /tmp/af-researcher-c/p03-trace.json
python3 -B witness.py trace main-n13-plus-m17-k14 > /tmp/af-researcher-c/p03-midpoint.json
cmp evidence/trace.json /tmp/af-researcher-c/p03-trace.json
cmp evidence/midpoint.json /tmp/af-researcher-c/p03-midpoint.json
python3 -B figure.py /tmp/af-researcher-c/p03-out/cases.csv /tmp/af-researcher-c/p03.png
cmp evidence/cancellation.png /tmp/af-researcher-c/p03.png
```

Six tests passed. All six regenerated files matched byte for byte, including the 1,444-row raw table with SHA-256 `70ba952cbc8813580a9f0fc924dd446abe21be511945e88a26ba38eed7b84c5f`. The sweep classified 183 of 209 primary cases as successful and 9 of 480 main-grid rows as Decimal mismatches. The conjunctive hypothesis was refuted as preregistered.

## Independent precision challenge

I reconstructed the integer coefficients from binomial coefficients, read the binary64 input, and used the exact factored power as reference. The code below does not import the product evaluator.

```python
import csv
from decimal import localcontext, Decimal
from fractions import Fraction
from math import comb
rows = [r for r in csv.DictReader(open('evidence/cases.csv')) if r['family'] == 'main']
for digits in [80, 100, 160, 250, 400]:
    wrong = midpoints = 0
    with localcontext() as ctx:
        ctx.prec = digits
        for r in rows:
            x = Fraction(float.fromhex(r['x_hex']))
            n = int(r['degree'])
            truth = (x - 1)**n
            xd = Decimal(x.numerator) / Decimal(x.denominator)
            ans = Decimal(1)
            for j in range(1, n + 1):
                ans = ans * xd + Decimal((-1)**j * comb(n, j))
            if (guess := float(ans)) != float(truth):
                wrong += 1
                midpoints += (Fraction(guess) + Fraction(float(truth))) / 2 == truth
    print(digits, wrong, midpoints)
```

| Decimal digits | Mismatches / 480 | Mismatches at exact midpoints |
| ---: | ---: | ---: |
| 80 | 32 | 14 |
| 100 | 10 | 10 |
| 160 | 9 | 9 |
| 250 | 3 | 3 |
| 400 | 0 | 0 |

A second counterexample to universal sign improvement is `shifted-n7-plus-m17-k20`. The exact answer is positive, ordinary Horner returned 6.821210263296962e−13 and compensated Horner returned zero. Hence a smaller absolute error can still lose the sign.

**Verdict.** The reported rejection and the severity caveat reproduce. No accuracy correction is needed on the reviewed grid. An optional extension to the Decimal discussion in the README would report how many mismatches survive a higher precision. Preserve 160 digits in the registered endpoint and label the extra precision as a sensitivity test. No fix was inspected.
