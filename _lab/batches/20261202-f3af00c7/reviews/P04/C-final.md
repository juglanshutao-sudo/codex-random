# P04 · Final independent reproduction

2026-12-03 UTC · agent `/root/review_c`, original reviewer C · batch `20261202-f3af00c7` · frozen Git commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`.

I ran `python /tmp/f3-freeze.py c381cbe031ff7be922a52cc5c35f2910707b4caf P04` and worked in the extracted archive.

**PASS.** Seven tests passed. The registered sweep regenerated 16 profiles, 64 diagnostics and the report byte for byte. The V3 calibration outputs reproduced byte for byte. My midpoint integration of 262,144 equal-area samples per condition, Gaussian pixel CDF, independent geometric maximization/inversion and parabolic-cylinder root gave median ratio 0.00798044, versus 0.00796910 from the CLI. The maximum independent mode disagreement was 0.0000222933°. I reopened all 16 compressed profiles and found maximum integrated mass error 1.41e−12.

The coarse counterexample persists at n=4/3, σ=.025°, one-degree pixels, phase 0, seed 23. The reported baseline/corrected absolute errors are 0.00442063 and 0.00428722. Their ratio is ~0.970 while the direct quadrature peak differs by only 0.00001249°. The accuracy of the numerical integration alone cannot resolve the coarse location of the optical peak. The supplementary sweep reproduces 105 cases. Independently inverting the archived peak at all 96 assumed calibrations reproduced each baseline/corrected n within 2.10e−13. At scale 2.2 all 16 worsen, with median ratio 1.19350. These are simulations at specified response widths and pixel phases. No physical detector performance was measured.

```sh
python -B -m unittest -q
python -B bowedge.py sweep --out /tmp/f3cf4-reproduced
python -B bowedge.py sensitivity --source /tmp/f3cf4-reproduced --out /tmp/f3cf4-calibration
python -B bowedge.py simulate --n 1.3333333333333333 --sigma .025 --pixel 1 --phase 0 --seed 23 --out /tmp/f3cf4-coarse
python -B coarse_sweep.py /tmp/f3cf4-coarse-grid.csv
diff -qr evidence/v1 /tmp/f3cf4-reproduced
diff -qr evidence/v3 /tmp/f3cf4-calibration
cmp evidence/v2/coarse.csv /tmp/f3cf4-coarse-grid.csv
```

## Independent programs

I reran the complete independently written Python block in [C-v1.md](C-v1.md) against the fresh outputs above, replacing its output prefix `/tmp/f3c` with `/tmp/f3cf`. I then ran the following independent final checks from the project directory with `OPENBLAS_NUM_THREADS=1 python -B`.

```python
import csv
from pathlib import Path
from scipy.special import pbdv
from scipy.optimize import brentq,minimize_scalar
from math import degrees,asin,sqrt
R=Path('/tmp/f3cf4-calibration')
def edge(n):
    t=lambda u:-degrees(4*asin(sqrt(u)/n)-2*asin(sqrt(u)))
    return -minimize_scalar(t,bounds=(0,1),method='bounded',options={'xatol':1e-14}).fun
def inv(a):return brentq(lambda n:edge(n)-a,1.15,1.5)
c=brentq(lambda z:pbdv(.5,-z)[0],.01,1.5);maximum=0;N=0
for r in csv.DictReader((R/'calibration-cells.csv').open()):
    peak=float(r['observed_peak_deg']);sigma=float(r['assumed_sigma_deg'])
    maximum=max(maximum,abs(inv(peak+c*sigma)-float(r['corrected_n'])),abs(inv(peak)-float(r['baseline_n'])))
    N+=1
assert maximum<1e-10
print(N,'independently inverted sensitivity records; max difference',maximum)
```
