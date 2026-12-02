"""Optional external Householder cross-check. Requires NumPy and SciPy."""
import json
import numpy as np
import scipy
from scipy.linalg import get_lapack_funcs, qr
from qr_lab import EPS, arithmetic, factor, lauchli, measure

summary = {}
for precision in EPS:
    native = np.float32 if precision == 'binary32' else np.float64
    maxima = {impl: {"orth_fro": 0., "rel_residual": 0.} for impl in ('scalar','LAPACK')}
    for k in range(15):
        cols = lauchli(12, arithmetic(precision)(10.**-k))
        a = np.array(cols, dtype=native).T.copy(order='F')
        q0,r0,_ = factor(cols, 'Householder', precision)
        q,r = qr(a, mode='economic')
        assert q.dtype == r.dtype == native
        for impl, qc, rc in (('scalar',q0,r0), ('LAPACK',q.T.tolist(),r.T.tolist())):
            metrics, _ = measure(cols,qc,rc)
            for key in maxima[impl]:
                maxima[impl][key] = max(maxima[impl][key],metrics[key])
    for values in maxima.values():
        assert max(values.values()) < 100*12*EPS[precision]
    summary[precision] = dict(cases=15, routine=get_lapack_funcs('geqrf',(a,)).__name__,maxima=maxima)
print(json.dumps(dict(scipy=scipy.__version__,numpy=np.__version__,results=summary),indent=2))
