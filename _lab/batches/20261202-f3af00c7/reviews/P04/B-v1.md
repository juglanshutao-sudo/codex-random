# P04 Bowedge Index — independent method review B, V1

2026-12-02 UTC · Reviewer /root/review_b · Method, baselines, raw artifacts and edge inputs · Batch 20261202-f3af00c7/create_batch

Frozen commit `7695ce8a74004e1910cb1d84980c95a15f490c79`. I extracted this project alone using `python /tmp/f3-freeze.py 7695ce8a P04` and ran the following checks inside that snapshot.

**Disposition.** Pass for the 16 registered model conditions. Flag or improve numerical accuracy at coarse supported detector settings before a general custom-run accuracy claim.

**Execution.** I ran `python -B -m unittest -q` (5 passed) and `python -B bowedge.py sweep --out reviewer_result`. The sweep directory matched evidence/v1 byte-for-byte, including the compressed profiles. I reopened all 16 exported spectra, integrated their tabulated per-degree flux, reconstructed each three-point interpolant, solved the parabolic-cylinder-function zero D_(1/2)(−c)=0 for c, and inverted the geometric angle with a new scalar root calculation. Medians from the rounded spectra were 0.00143293866288 and 0.0000114192345735. Their ratio, 0.00796910215, recovers the reported ratio within 1.1e-9. Each integral was within 1e-10 of unity. The original fine-grid vs. direct integration peak maximum was 0.0000222932°, below the registered 0.003° check.

**Baselines and limits.** Both estimators use one detected curve and the same geometric inversion. The analytic fold coefficient receives no truth-index data. The method assumes known Gaussian width and equal ray-path throughput, with no photon noise. The direct integral varies the numerical implementation under the same physical laws. This provides a numerical control, while the optics and refractometry references motivate explicit limits on physical interpretation. The numerical ratio concerns fixed, equally weighted cells.

**Coarse-pixel case.** I compared 105 custom settings using n of 1.2, 1.3333333333 and 1.41, five sigma/pixel pairs and seven grid phases. The largest observed disagreement was reproduced by `python -B bowedge.py simulate --n 1.3333333333 --sigma 0.3 --pixel 1 --phase 0.66 --seed 17 --out reviewer_coarse`. The histogram peak was 41.47016470595° and the direct integral gave 41.47636212733°, a gap of 0.00619742°. The baseline and corrected absolute refractive-index errors were 0.00387424 and 0.00227961. This user-selectable setting falls outside the registered pixel grid. Its discrepancy exceeds the 0.003° numerical tolerance used for the registered report. The single-run JSON exposes both values but does not flag the discrepancy. Refine angular bins when the pixel is coarse relative to sigma, or explicitly surface discrepancy and failed tolerance for the custom run. Recheck this input and preserve the original fixed-grid verdict.

## Independent check source

After the main workflow above, run this source from the project root with `PYTHONPATH=. python -B`.

```python
import csv,gzip,numpy as np
from scipy.special import pbdv
from scipy.optimize import brentq
from optics import Acquisition,observe,reduction
from pathlib import Path
rows=list(csv.DictReader(open('reviewer_result/conditions.csv')))
err=[[],[]]
c=brentq(lambda z:pbdv(.5,-z)[0],0,2)
def max_angle(n):
    i=np.arcsin(np.sqrt((4-n*n)/3))
    return np.rad2deg(4*np.arcsin(np.sin(i)/n)-2*i)
for r in rows:
    n=float(r['n']);s=float(r['sigma_deg'])
    p=Path(f'reviewer_result/profiles/n{n:.2f}_sigma{s:.2f}.csv.gz')
    x,y=np.loadtxt(p,delimiter=',',skiprows=1).T
    k=np.argmax(y);a,b,d=y[k-1:k+2];peak=x[k]+.5*(x[k+1]-x[k])*(a-d)/(a-2*b+d)
    for dx,bag in zip([0,c*s],err):
        val=brentq(lambda j:max_angle(j)-peak-dx,1.1,1.9)
        bag.append(abs(val-n))
    assert abs(np.sum(y)*.025-1)<1e-10
print('reopened profiles; medians, ratio',len(rows),[np.median(a) for a in err],np.median(err[1])/np.median(err[0]))
for n in (1.2,1.33,1.41):
    for phase in (0,.25,.5,.75):
        a=Acquisition(n,.025,1,17,phase);r=reduction(a,*observe(a))
        if r['corrected_abs']>=r['baseline_abs']:
            print('coarse-pixel counterexample',n,phase,r['baseline_abs'],r['corrected_abs'])
```
