# P03 · Horner Witness · methods and implementation review

Independent reviewer B, research_method. Examined immutable commit `9aeff9f25ea9baa25310fc04d1465ea2cb5446dc`. CPython 3.12.14 on Linux x86_64.

From the repository, the reviewed source can be extracted with `git archive 9aeff9f25ea9baa25310fc04d1465ea2cb5446dc horner-witness--af1d--p03 | tar -x -C /tmp/af-method-rev`. The commands below run in the extracted project directory.

## Scientific assessment

The methods share coefficients, exact dyadic inputs, arithmetic format, denominator and error criteria. The study makes an accuracy comparison and allows the compensated calculation more operations. Its shifted, positive-coefficient and exact-root controls retain their separate denominators. The registered conclusion is falsifiable even if compensation performs well, because it also requires the finite-precision reference to get all binary64 roundings right. The cited compensated Horner algorithm supplies the residual scheme, and the exact rational polynomial provides a stronger audit than agreement between two floating-point evaluators.

A second computation reconstructs the signed dyadic perturbation directly from each case ID. It obtains the condition number and relative errors with fractions, tests eligibility using exact comparisons and checks the least-significant bit of the correct binary64 value for each disagreement. All nine discrepancies are actual ties, the exact rounding chooses an even neighbor, and all share (n,m)=(13,17).

## Reproduction

```sh
python -B -m unittest -v
python -B witness.py sweep --out /tmp/af-method-rev/out03 && cmp evidence/summary.json /tmp/af-method-rev/out03/summary.json && cmp evidence/cases.csv /tmp/af-method-rev/out03/cases.csv && cmp evidence/report.md /tmp/af-method-rev/out03/report.md
```

All comparisons exited 0. The unit-test runner concluded:

```text
Ran 6 tests in 0.280s

OK
```

## Finding and disposition

**Requested correction.** `witness.py:summarize/report` trusts its input grid and prints a fixed denominator of 480. Removing precisely the nine conflicting rows changes the verdict to support while the generated summary still says 480. This is a demonstrable path for a future grid-generation or filtering error to hide a refutation. The archived grid is complete and refutes the declared claim. Validate the expected case IDs and duplicates independently of the supplied rows, and take displayed denominators from validated observations. Retest this omission, one repeated row and the genuine full grid.

```sh
python -B - <<'PYTEST'
import witness as w
rows=[w.evaluate(c)[0] for c in w.cases()]
keep=[r for r in rows if r['family']!='main' or r['decimal_matches']]
s=w.summarize(keep)
print('removed',len(rows)-len(keep),'verdict',s['verdict'])
print(w.report(s).splitlines()[2])
PYTEST
```

Observed output

```text
removed 9 verdict supported within declared grid
**Supported within declared grid.** 183 of 209 primary rows met both accuracy targets (87.6%, required 80%). The 160-digit result differed from correctly rounded exact truth on 0 of 480 main-grid rows.
```

## Independent probe

Save this code as `/tmp/af-method-rev/probe03.py`. Run `PYTHONPATH=. python -B /tmp/af-method-rev/probe03.py` from the extracted project directory.

```python
import csv, re, struct
from fractions import Fraction as Q
from decimal import Decimal
from collections import Counter
rows=list(csv.DictReader(open('evidence/cases.csv')))
counts=Counter(); discrep=[]; max_truth=0
for row in rows:
    if row['family']!='main':continue
    n,side,m,k=re.fullmatch(r'main-n(\d+)-(plus|minus)-m(\d+)-k(\d+)',row['case']).groups()
    n,m,k=map(int,(n,m,k))
    d=Q(m if side=='plus' else -m,2**k)
    y=d**n
    cond=(2+d)**n/abs(y)
    assert Q(row['truth'])==y
    h=abs(Q(float(row['ordinary']))-y)
    c=abs(Q(float(row['compensated']))-y)
    counts['main']+=1
    if 10**8<=cond<=10**24:
        counts['primary']+=1
        counts['qualifies']+=int(h>c and h>=100*c and c<abs(y)/10**6)
        counts['ordinary_exact']+=int(h==0)
    candidate=float(Decimal(row['decimal160']))
    if candidate!=float(y):
        exact=float(y)
        assert (Q(candidate)+Q(exact))/2==y
        assert int.from_bytes(struct.pack('>d',exact),'big')%2==0
        discrep.append((n,m))
print('counts',dict(counts),'midpoint failures',len(discrep),'parameters',sorted(set(discrep)))
```

Observed output (exit 0):

```text
counts {'main': 480, 'primary': 209, 'qualifies': 183, 'ordinary_exact': 26} midpoint failures 9 parameters [(13, 17)]
```
