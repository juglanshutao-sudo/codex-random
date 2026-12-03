# P04 Bowedge Index — final independent method review B

2026-12-03 UTC · Reviewer /root/review_b · Method, baselines, raw data and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `c381cbe031ff7be922a52cc5c35f2910707b4caf`. I extracted a new isolated project tree with `python /tmp/f3-freeze.py c381cbe0 P04` and ran the workflows below there.

**Pass.** The V1 coarse-pixel integration defect is closed on its original input. I ran `python -B bowedge.py simulate --n 1.3333333333 --sigma 0.3 --pixel 1 --phase 0.66 --seed 17 --out reviewer_custom`. The computed peak of 41.47637286334° and direct reference 41.47636212733° differ by 0.000010736°, down from 0.00619742° in V1. The exported peak_check_passed agrees with the 0.003° tolerance.

**Reproduction.** I ran `python -B -m unittest -q` (7 passed), `python -B bowedge.py sweep --out reviewer_result`, `python -B bowedge.py sensitivity --source reviewer_result --out reviewer_calibration`, and `python -B coarse_sweep.py reviewer_coarse.csv`. The two directories and the 105-case coarse table matched the three corresponding checked-in outputs byte-for-byte. The largest coarse-grid peak difference was 0.000020975°. Even with this numerical agreement, 78 of the 105 cases failed to halve the refractive-index error. The registered grid still yielded a median corrected/baseline ratio of 0.0079691032. I reopened its 16 raw spectra and repeated the [independent V1 reconstruction](B-v1.md).

**Calibration extension.** Starting with the new 96-cell table, I independently solved the parabolic-cylinder-function zero for the fold shift and inverted the geometric angle for each baseline and corrected condition. Every estimate agreed within 1e-11. At width multipliers 0.5, 0.9, 1.0, 1.1, 1.5 and 2.2, the independently calculated median ratios were 0.4993674, 0.0997584, 0.0079691, 0.0997481, 0.4981663 and 1.1934976. At 2.2 every one of the 16 cells was worse than the uncorrected estimate; the baseline and observed detector curves stay fixed.

**Scope.** The integration comparison tests numerics under a shared idealized physical model. Agreement gives no guarantee that a coarse detector contains enough information for the promised factor of two, or that the assumed blur is calibrated on a physical instrument. The exploratory cases and limitations make those boundaries observable. No open material numerical issue was found on the tested grids.

## Additional independent check source

Run from the extracted project root after creating the indicated reviewer outputs.

```python
import csv,statistics,json
from pathlib import Path
from math import asin,sqrt,degrees
from scipy.optimize import brentq
from scipy.special import pbdv
r=json.load(open('reviewer_custom/inversion.json'))
gap=abs(r['peak_deg']-r['direct_integral_peak_deg'])
assert r['peak_check_passed'] == (gap<.003)
print('original issue',r['peak_deg'],r['direct_integral_peak_deg'],gap)
rows=list(csv.DictReader(open('reviewer_calibration/calibration-cells.csv')));groups={}
c=brentq(lambda x:pbdv(.5,-x)[0],0,2)
def edge(n):
 b=sqrt((4-n*n)/3)
 return degrees(4*asin(b/n)-2*asin(b))
for a in rows:
 f=float(a['scale_factor']);p=float(a['observed_peak_deg']);s=float(a['generated_sigma_deg']);n=float(a['n'])
 measured=brentq(lambda x:edge(x)-p,1.1,1.9)
 corrected=brentq(lambda x:edge(x)-p-c*s*f,1.1,1.9)
 assert abs(measured-float(a['baseline_n']))<1e-11 and abs(corrected-float(a['corrected_n']))<1e-11
 groups.setdefault(f,[]).append((abs(measured-n),abs(corrected-n)))
for f, vals in sorted(groups.items()):
 b,a=zip(*vals); print(f,len(b),round(statistics.median(a)/statistics.median(b),7),sum(x<y for x,y in zip(b,a)))
```
