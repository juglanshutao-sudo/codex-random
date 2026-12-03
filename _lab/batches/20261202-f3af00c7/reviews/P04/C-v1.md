# P04 independent reproduction · V1

2026-12-02 UTC · reviewer C, agent `/root/review_c` · create_batch `20261202-f3af00c7` · immutable commit `7695ce8a74004e1910cb1d84980c95a15f490c79`.

I extracted the project with `python /tmp/f3-freeze.py 7695ce8a P04` and worked in that archive. The following commands run there with fresh output paths.

**Verdict.** The registered 16-condition median-error hypothesis passes independent numerical reproduction. The benefit declines substantially for coarse pixels.

I read the frozen protocol and both integration paths. The meteorology reference motivates the angle geometry. The Airy/Mie and experimental rainbow references describe physics outside this simulation. I reran all conditions and reopened every compressed profile. I also opened the comparison PNG. Its left panel shows a progressive inward mode shift at n=1.33, and its right panel shows lower corrected errors in each of the 16 paired cells. Files from the sweep were byte-identical to the reference. Five shipping tests passed.

```sh
python -B -m unittest -q
python -B bowedge.py sweep --out /tmp/f3c4-reproduced
diff -qr evidence/v1 /tmp/f3c4-reproduced
python -B bowedge.py simulate --n 1.3333333333333333 --sigma .025 --pixel 1 --phase 0 --seed 23 --out /tmp/f3c4-coarse
```

My oracle uses a deterministic equal-area midpoint grid of 262,144 impact samples, normal CDF differences for pixel probabilities, a parabolic-cylinder zero for c, and a scalar numerical maximum of the geometric angle for each inverse. It shares the stated physical model but uses neither the project integrators nor its inversion code. Using the observed maximum cell and its two neighbors gave maximum peak disagreement 0.0000222933° and medians 0.00143287955 and 0.00001143501, ratio 0.00798044. The shipping result was 0.00796910. Maximum integrated mass error on reopened text profiles was 1.41e−12. These checks test peak interpolation near the measured mode, while the global maximum was found directly on each full archived spectrum.

At n=4/3, σ=.025°, pixel width 1°, phase zero, the simulator returned peak 41.39179135°, direct-integral 41.39180279°, and errors 0.00442062 and 0.00428722. The corrected/baseline ratio is about 0.970, above the 0.5 threshold. The README conditions its empirical result on the registered pixel width. This custom case is a reusable boundary example. No experimental validation of droplets or other response shapes follows from the simulated curves.

## Independently executed oracle

Run this Python program from the extracted project directory after the commands above. The outputs named in this listing are temporary reviewer outputs.

```python
import numpy as np,csv,gzip,json
from pathlib import Path
from scipy.special import ndtr,pbdv
from scipy.optimize import brentq,minimize_scalar
R=Path('/tmp/f3c4-reproduced')
# For one internal reflection, deviation from backscatter is 4r-2i.
def theta(u,n):return np.degrees(4*np.arcsin(np.sqrt(u)/n)-2*np.arcsin(np.sqrt(u)))
def edge(n):return -minimize_scalar(lambda u:-theta(u,n),bounds=(0,1),method='bounded',options={'xatol':1e-14}).fun
def inv(a):return brentq(lambda n:edge(n)-a,1.15,1.5)
c=brentq(lambda z:pbdv(.5,-z)[0],.01,1.5)
u=(np.arange(1<<18)+.5)/(1<<18)
errors=[];deltas=[];mass=[]
for r in csv.DictReader((R/'conditions.csv').open()):
    n,s=map(float,(r['n'],r['sigma_deg'])); pitch=float(r['pixel_deg'])
    with gzip.open(R/f'profiles/n{n:.2f}_sigma{s:.2f}.csv.gz') as f:x,y=np.loadtxt(f,delimiter=',',skiprows=1).T
    k=np.argmax(y); xx=x[k-1:k+2]; angle=theta(u,n)
    flux=np.array([np.mean(ndtr((a+pitch/2-angle)/s)-ndtr((a-pitch/2-angle)/s))/pitch for a in xx])
    def peak(v):return x[k]+.5*pitch*(v[0]-v[2])/(v[0]-2*v[1]+v[2])
    p=peak(flux); g=peak(y[k-1:k+2]); deltas.append(abs(p-g)); mass.append(abs(y.sum()*pitch-1))
    errors.append([abs(inv(p)-n),abs(inv(p+c*s)-n)])
e=np.median(errors,axis=0);print('midpoint oracle',e,e[1]/e[0],max(deltas),max(mass))
assert max(deltas)<.003 and e[1]/e[0]<.5
```
