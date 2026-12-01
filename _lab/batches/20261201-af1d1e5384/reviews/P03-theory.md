# Horner Witness · independent scientific review A

Reviewer `/root/research_theory` assessed hypothesis, attribution, precision, conditioning and reproducibility. Immutable tree **9aeff9f25ea9baa25310fc04d1465ea2cb5446dc**, project `horner-witness--af1d--p03`. Extracted using `git archive <hash> <project> | tar -x -C /tmp/af-theory-reviews`. CPython 3.12.14, Linux 6.18.64 x86_64.

**The predeclared compound hypothesis is refuted. Clarify scientific attribution.** The 183/209 accuracy successes clear the 80% gate. Nine of 480 Decimal reference discrepancies violate the second gate even though the compensation criterion passes. Exact double wins count as ties. The ordinary implementation, compensator and exact rational truth all have the same binary64 inputs and coefficient order. The shifted family tests transfer across a related polynomial family. Frequencies on this deterministic grid cannot characterize arbitrary coefficients.

The authors of the cited compensation scheme expressly used expanded (x−1)ⁿ and varied conditioning in their own numerical experiment, section 5.2. The project's protocol describes their algorithm but overlooks this direct overlap in experimental design. Credit the earlier experiment explicitly in the README. The fixed dyadic points, error-score rules, transfer control and audit of decimal midpoint rounding distinguish this replication. [Graillat, Langlois and Louvet, section 5.2](https://graillat.perso.lip6.fr/papers/rr2005-04.pdf)

## Independent checks

From the extracted directory:

```sh
python -B -m unittest -q
python -B witness.py sweep --out /tmp/af-theory-replay03
cmp evidence/cases.csv /tmp/af-theory-replay03/cases.csv
cmp evidence/summary.json /tmp/af-theory-replay03/summary.json
cmp evidence/report.md /tmp/af-theory-replay03/report.md
```

Six tests passed. All three comparisons exited 0. I recomputed the finite-precision diagnostic independently from the archived inputs:

```python
import csv, math
from decimal import Decimal, localcontext
from fractions import Fraction as F

rows = [r for r in csv.DictReader(open("evidence/cases.csv")) if r["family"]=="main"]
for prec in (80,120,160,200,240,320):
    mismatch = ties = 0
    with localcontext() as ctx:
        ctx.prec = prec
        for r in rows:
            x = Decimal.from_float(float.fromhex(r["x_hex"]))
            co = list(map(int,r["coefficients_desc"].split()))
            d = Decimal(co[0])
            for a in co[1:]:
                d = d*x+a
            t = (F(x)-1)**int(r["multiplicity"])
            assert t == F(r["truth"])
            best = float(t)
            neighbor = math.nextafter(best, math.inf if t>F(best) else -math.inf)
            mismatch += float(d) != best
            ties += (F(best)+F(neighbor))/2 == t
    print(prec,mismatch,ties)
```

Across the 480 main cases, exact midpoint counts were 30 at every precision. Mismatches were respectively 32, 12, 9, 6, 5 and 0. At 160 digits the nine mismatches lie in the exact tie subset, as the published trace demonstrates. This sensitivity check explains why a more accurate finite decimal still sometimes chooses the opposite binary neighbor. The original test's 160 digits and nine failures must remain in the formal verdict. If the report adds another precision, label it exploratory and rerun the associated comparison.
