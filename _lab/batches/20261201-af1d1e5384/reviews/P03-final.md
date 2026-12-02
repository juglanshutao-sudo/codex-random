# Horner Witness · independent final retest

Reviewer `/root/p12` independently retested frozen commit `70b51edc3b5d1c66cb709cdee38b5f367f6d86de` from tracked files extracted with `git archive`. Environment used CPython 3.12.14 on Linux 6.18.64 x86_64, with SciPy 1.17.0 and Matplotlib 3.10.8 available.

**Pass with the formal hypothesis refuted.** Removing the nine conflicting rows, appending a duplicate and replacing a row with a duplicate all trigger the grid check. The valid table retains 183/209 qualifying primary cases and nine of 480 reference mismatches. The README credits the repeated-root experiment in section 5.2 of the prior work. I independently rebuilt the polynomial from binomial coefficients, evaluated exact rational factored powers, and recomputed the *identities* of all seven precision mismatch sets. Every set matched. The shifted positive-truth case still demonstrates a lost sign.

## Reproduction

Run from the repository root with a fresh temporary directory. All 7 tests passed and every listed file comparison exited 0.

```sh
R=$(mktemp -d)
git archive 70b51edc3b5d1c66cb709cdee38b5f367f6d86de horner-witness--af1d--p03 | tar -x -C "$R"
cd "$R/horner-witness--af1d--p03"
python -B -m unittest -v
python -B witness.py sweep --out ../replay03
for f in cases.csv summary.json report.md; do cmp "evidence/$f" "../replay03/$f"; done
python -B witness.py precision > ../precision03.json
cmp evidence/precision.json ../precision03.json
python -B witness.py trace main-n10-plus-m23-k12 > ../trace03.json
python -B witness.py trace main-n13-plus-m17-k14 > ../midpoint03.json
cmp evidence/trace.json ../trace03.json
cmp evidence/midpoint.json ../midpoint03.json
python -B figure.py ../replay03/cases.csv ../plot03.png
cmp evidence/cancellation.png ../plot03.png
```

## Independent probes

From the extracted project, the following probe returned exit 0.

```sh
PYTHONPATH=. python -B - <<'PY'
import csv, json
from fractions import Fraction
from decimal import Decimal,localcontext
from math import comb
import witness as w
rows=[w.evaluate(c)[0] for c in w.cases()]
filtered=[r for r in rows if r['family']!='main' or r['decimal_matches']]
for label,subset in [('omit mismatches',filtered),('repeat',rows+[rows[0]]),('replace row',rows[:-1]+[rows[0]])]:
    try: w.summarize(subset)
    except ValueError as e: print(label,len(subset),str(e))
    else: raise AssertionError(label)
raw=list(csv.DictReader(open('evidence/cases.csv')))
for expected in json.load(open('evidence/precision.json')):
    wrong=set()
    with localcontext() as context:
        context.prec=expected['digits']
        for row in raw:
            if row['family']!='main': continue
            x=float.fromhex(row['x_hex']); n=int(row['degree']); val=Decimal(1); xd=Decimal.from_float(x)
            for k in range(1,n+1):
                val=val*xd+(-1)**k*comb(n,k)
            if float(val)!=float((Fraction(x)-1)**n): wrong.add(row['case'])
    assert wrong==set(expected['failed_cases'])
    print(expected['digits'],len(wrong))
row=next(r for r in raw if r['case']=='shifted-n7-plus-m17-k20')
assert Fraction(row['truth'])>0 and float(row['ordinary'])>0 and float(row['compensated'])==0
print('shifted sign example',row['ordinary'],row['compensated'])
PY
```

Observed output

```text
omit mismatches 1435 registered grid needs each main and control case exactly once
repeat 1445 registered grid needs each main and control case exactly once
replace row 1444 registered grid needs each main and control case exactly once
80 32
100 10
160 9
200 6
250 3
320 0
400 0
shifted sign example 6.821210263296962e-13 0.0
```
