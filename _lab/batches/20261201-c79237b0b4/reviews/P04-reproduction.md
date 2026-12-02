# P04 independent reproduction

Reviewer `/root/p06` (Citation Hop author, independent of this research project). Reviewed V1 `875730c1e52319a98914bb2a2766bc612b9aa06c` on Linux, CPython 3.12.14. Ran in a separate directory. Each reviewed file below matched the committed bytes. P02 used NumPy 2.3.5.

## Result

9 tests passed. All four artifacts matched byte for byte. The reproduced report found 6/6 H1 cells below the IID benchmark, H2 RMSE 0.457148 vs 0.176777 at 8 particles and zero at 64, and H3 101/256 zero-completion random runs. A different state-probability dynamic program gave exact population zero-completion probability 0.3948014, conditional bias −0.3261750 and conditional RMSE 0.4468581 at the 16-move cutoff. The empirical conditional RMSE 0.448197 is compatible. Independent modular string counts also matched every one of the 768 archived fixed-particle/all-phase observations.

## Counterexample and requested action

No blocking correctness issue in the reviewed claims. The conditioning in H3 matters even when every input walk eventually absorbs; the new exact population baseline quantifies it and can serve as an independent regression oracle.

## Reproduce the checks

Run in a fresh copy of `turnstile-bench--c792--p04`.

```sh
python3 -B -m unittest -v
python3 -B turnstile.py bench replay
diff -rq evidence/v1 replay
```

The dataset comparison exited 0. The following independent diagnostic uses the data generated above.

```sh
python3 -B - <<'PYTHON'
from collections import defaultdict
from fractions import Fraction as F
from math import sqrt
import csv
rows=list(csv.DictReader(open('replay/runs.csv')))
# Exact population distribution at a move cutoff, by transient vertex, completions and hits.
d={('S',0,0):F(1)}
for n in range(16):
    new=defaultdict(F)
    for (v,c,h),m in d.items():
        if v=='S':
            new['G',c,h]+=m/2;new['S',c+1,h]+=m/2
        else:
            new['G',c,h]+=m*63/64;new['S',c+1,h+1]+=m/64
    d=new
p0=sum(m for (v,c,h),m in d.items() if c==0)
den=1-p0
mse=sum((F(h,c)-F(1,2))**2*w for (v,c,h),w in d.items() if c)/den
bias=sum((F(h,c)-F(1,2))*w for (v,c,h),w in d.items() if c)/den
print('zero completion',float(p0),'conditional bias / RMSE',float(bias),sqrt(float(mse)))
assert p0==F(1,2)*F(63,64)**15
# Independent check on each hit count across all phases and six budgets.
nrows=0
for r in rows:
    if r['unit']=='chips' and r['method']=='rotor-offset':
        k,n=int(r['key']),int(r['budget'])
        word='L'*32+'R'*32 if r['graph']=='clustered' else 'LR'*32
        assert int(r['right'])==sum(word[(k+i)%64]=='R' for i in range(n))
        nrows+=1
print('phase counts checked',nrows)
PYTHON
```

Observed output:

```text
zero completion 0.39480135666967003 conditional bias / RMSE -0.32617501792232145 0.44685807675244915
phase counts checked 768
```

## SHA-256 at review

```text
b4393b40fa5e6929265e6e38243c2b5595c237602a24801d429d2b5891a10d70  PREREG.md
c9c1c230587391293cf59260388254d32484fe0362650f90a6134c1449470a85  README.md
aad608b9423afb18585b3339411487140c3b29f8180137c1ed7e75b053d53aa4  model.py
d7599ce6d83671ee87a617c5bfce548744ff0f24883924a7fc7d4df9e8b87deb  turnstile.py
72ccefe9882e0fb4c6e4130809cc66adf659aef548d008d2f20e966ed084b8ea  test_turnstile.py
0f6a1a1b24922466ae5964651e7e32f40403749ece48be8f2f1cc24f8bcbe401  evidence/v1/runs.csv
50e8f32e3bcc04df577dc6db127f671c667c2d1cd7a68733da14979bd5ecd22b  evidence/v1/graphs.json
989d93f9df1e09972ffbec50d1202c1a117c9e5dce90ba02c4af766a2bb02f23  evidence/v1/summary.csv
97339090fe1f56a54dffba32ef3eb3536ae26f101ef42974c0be40d59243c5fd  evidence/v1/findings.txt
```

## Independent V2/V3 retest

The new `python3 -B exact.py oracle gate --moves 16` reproduced the saved JSON byte for byte and agrees with the independent gate distribution above. `python3 -B exact.py certificate all --chips 509` produced a byte-identical certificate file. All 15 tests passed. Reviewed exact.py SHA-256 `7d77adce23fb58e2b3935e0a562ff2c1393d2502b8da716fe74dfbaaa5e0d328`; certificate artifact SHA-256 `4afe00c261586824abed6b698bbfc33a15c32910b990558b968a191c95939ed4`.

To test an additional topology, used A→[R,B,B], B→[L,A,L,R], starting at A. The independent equations 3a=1+2b and 4b=a+1 give a=3/5. Enumerated every one of the 3×4 initial rotor cursor configurations in a separate direct walker and evaluated each of 91 completed chips. The greatest absolute hit-count discrepancy across 1,092 completions was 4/5, within the reported all-phase bound of 1. No further change requested.
