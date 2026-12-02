# Independent reproduction review

Reviewer task `/root/reproduce` · 2026-12-01 UTC · project P03 · frozen commit `321021b52156c79e8bd92de99945d899042fdfae`

**V1 verdict.** The registered numerical results, verdict and figure reproduce. A minimally sampled custom comparison can overstate a measured width by 52%, so the numerical stability reported for the registered grids applies to those grids.

## Frozen reproduction

I extracted the named project directly from its frozen Git tree to a scratch directory. Environment: Linux, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8. No project implementation was modified during these checks.

```sh
cd /workspace/codex-random
mkdir -p /tmp/repro-b19e-p03
git archive 321021b52156c79e8bd92de99945d899042fdfae gibbs-margin--b19e--p03 | tar -x -C /tmp/repro-b19e-p03
cd /tmp/repro-b19e-p03/gibbs-margin--b19e--p03
export MPLCONFIGDIR=/tmp/mpl-repro-b19e OPENBLAS_NUM_THREADS=1
python3 margin.py experiment review-output && python3 figure.py review-output review-output/step-response.png && for f in controls.csv pulses.csv sensitivity.csv witness.csv verdict.json step-response.png; do cmp evidence/$f review-output/$f || exit 1; done
```

All four CSV files, verdict JSON and rendered PNG matched byte for byte. The CLI returned true for H1, H2, H3 and the independent peak. Fontconfig printed cache permission messages while rendering; the PNG comparison succeeded.

## Independent spatial-domain calculation

Direct integration of the normalized Fejér kernel over the pulse support agreed with 36 off-grid Fourier synthesis values within 1e−12. The witness spans unregistered duties and both even and odd highest harmonics.

```sh
python3 - <<'PY'
from scipy.integrate import quad
import numpy as np
from gibbs import pulse_coefficients, synthesize, weights
for k in (1,6,14,30):
 for d in (.063,.381,.971):
  coef=pulse_coefficients(d,k)*weights('fejer',k)
  for x in (-.27,.019,.41):
   def kernel(t):
    u=x-t
    return (k+1)*(np.sinc((k+1)*u)/np.sinc(u))**2
   q=quad(kernel,0,d,epsabs=1e-12)[0]
   z=float(synthesize(d,coef,np.array(x)))
   assert abs(q-z)<1e-12,(d,k,x,q,z)
print("36 off-grid Fejer values match convolution within 1e-12")
PY
```

### Width sensitivity at an accepted grid size

For duty 1/3 and K=14, the legal 30-sample grid yielded Dirichlet widths `0.04515667` versus `0.02969378` turns at 32,768 points (+52.07%). The Fejér widths were `0.08170929` versus `0.07192344` (+13.61%). With minimal samples per cycle, piecewise linear interpolation between sample values can dominate the numerical error. These custom conditions are outside the registered grids. The grid comparison provides a reproducible boundary for interpreting arbitrary CLI output.

```sh
python3 - <<'PY'
from gibbs import analyze
for m in ('dirichlet','fejer'):
 w=[analyze(1/3,14,p,m)['width'] for p in (30,32768)]
 print(m, *(f'{x:.8f}' for x in w),f'{100*(w[0]/w[1]-1):.2f}%')
PY
```
