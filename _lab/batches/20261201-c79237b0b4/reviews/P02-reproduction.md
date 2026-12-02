# P02 independent reproduction

Reviewer `/root/p06` (Citation Hop author, independent of this research project). Reviewed V1 `875730c1e52319a98914bb2a2766bc612b9aa06c` on Linux, CPython 3.12.14. Ran in a separate directory. Each reviewed file below matched the committed bytes. P02 used NumPy 2.3.5.

## Result

9 tests passed. All three published study files reproduced byte for byte. Computing signed errors from estimated and target bins before taking absolute values gave the registered MAE ratio 0.0631412 and exactly 43 threshold exceedances. For a fresh 129-point, 20-phase ensemble, interpolation buys about 0.335 bin at a midband carrier and only 0.042 and 0.088 bin near the endpoints. The published claim is properly limited to its carrier. The endpoint stress supports the planned V3 sweep.

## Counterexample and requested action

Low-severity numerical issue in the general CLI: a positive subnormal sample rate can yield exactly 0 Hz for a nonzero bin even when the correctly rounded answer is representable. Here width rounded to zero in the intermediate division. Compute (bin/count)*sample_rate or document and reject rates that cannot be converted accurately. The preregistered 8192 Hz results are unaffected.

## Reproduce the checks

Run in a fresh copy of `phase-ballot--c792--p02`.

```sh
python3 -B -m unittest -v
python3 -B ballot.py study reproduced
diff -rq evidence/registered reproduced
```

The dataset comparison exited 0. The following independent diagnostic uses the data generated above.

```sh
python3 -B - <<'PYTHON'
import csv,statistics
import numpy as np
from spectral import estimate
data=list(csv.DictReader(open('reproduced/trials.csv')))
main=[r for r in data if (r['condition'],r['window'])==('moderate','hann')]
near=[r for r in data if (r['condition'],r['window'])==('unresolved','hann')]
err=lambda r,m: abs(float(r[m+'_bin'])-float(r['target_bin']))
print('ratio',sum(err(r,'quadratic') for r in main)/sum(err(r,'integer') for r in main),
      'excess',sum(err(r,'quadratic')-err(r,'integer')>=.10 for r in near))
for k in [.35, 25.35, 63.65]:
    vals=[]
    for phase in np.arange(20)*np.pi/10:
        y=np.cos(2*np.pi*k*np.arange(129)/129+phase)
        a=estimate(y,1,'hann')
        vals.append((abs(a.integer_bin-k),abs(a.quadratic_bin-k),a.fit_status))
    print('k', k,'mean errors', statistics.mean(a for a,b,s in vals),statistics.mean(b for a,b,s in vals),
          'edge',sum(s=='edge' for a,b,s in vals))
z=np.cos(2*np.pi*16*np.arange(128)/128)
a=estimate(z,1e-322,'rectangular')
print('subnormal rate',a.integer_hz, 'expected',float(np.longdouble(1e-322)*16/128))
PYTHON
```

Observed output:

```text
ratio 0.0631411956864676 excess 43
k 0.35 mean errors 0.41 0.3683791962844252 edge 16
k 25.35 mean errors 0.3500000000000014 0.014947249228386816 edge 0
k 63.65 mean errors 0.41000000000000086 0.3215394036217255 edge 16
subnormal rate 0.0 expected 1e-323
```

## SHA-256 at review

```text
51bce8c0e52d4f226650c3129229a43fbe62c3730979874b342c0ec6374c635d  protocol.json
f098d5907b10c48ecda54fd7351224f7f50df36197afc998107869d92dd1a35f  README.md
d6ca434fc5ef50f27102850b59cca6460a63ca141b5784b63949889d268a31e8  spectral.py
5d25584ac3de361088e919b1c2f8ff8ed4b8a9027212e73567c03b27bf080dec  ballot.py
e33a114db84dc75002b21e0d8d251ac2eeab74bc5d3ad03a70f75c73c29164f4  study.py
b1cff14887fa70adbaf4bf2975b9769483403a9d72086e8ad91eb8b0bd2b3a18  test_phase.py
dd45d0e5ca0f600487e33ffc6b99b6587bb9475ef12416f713ea47efd9eacebd  evidence/registered/trials.csv
2510a835ae9684f66c280669c588f54b60503fdf861e6ea131aa7cfffba5afdd  evidence/registered/summary.csv
eb70c72749786ea35fc6e62d259b766262cbf1202a037860f94259d2f9517dd7  evidence/registered/result.json
```

## Independent V2/V3 retest — closed

Captured the revised project in a fresh temporary copy. The underflow reproducer printed 1e-323 Hz, equal to the long-double result rounded to binary64. All 12 tests passed with `python3 -B -m unittest -q`. Running `python3 -B ballot.py supplement reproduced` and `diff -rq evidence/supplement reproduced` returned zero. All four supplemental files reproduced byte for byte.

For an independent numerical check I rebuilt each signal from the protocol’s sampled phases, carriers and noise streams, multiplied by an independently expressed cosine Hann window, took the rFFT, then solved the three log-magnitude values with `numpy.polyfit([-1,0,1], log_magnitudes, 2)`. At an endpoint I used the raw peak bin. Across 96 matched-control estimates the largest absolute discrepancy was 7.11e-15 bin. Across 1,344 sweep rows it was 1.43e-14 bin. Using the same two generator phase draws and the same noise under each matched condition confirmed all 48 paired increases. Mean absolute errors were 0.2688014 with the second tone and 0.0021598 without it. The V1 numerical issue is closed and the supplemental results reproduced.

```text
21ff0508a2dca68933529d99562afa9c605418abeedb640e647feaaae5a0ae0b  spectral.py
631d652d4d27312d9a12cbf5fdb870dbc225039b0ee2d98397107e63a9ab10b0  supplement.py
0b17a5095f511f5e7fb684f6a0db3a4a50b80050e97fcfeafbba95c2971c156f  study.py
fba15d02ba93201d8481299641d1cc819ed31809ff049f64ce712f7e6ac0bac4  evidence/supplement/result.json
```
