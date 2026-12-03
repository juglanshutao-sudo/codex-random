"""Run from the P02 freeze with python -B /path/to/probe.py."""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
import scipy
from scipy.linalg import dft, svdvals

def replay(cfg):
    with tempfile.TemporaryDirectory() as work:
        case, output = Path(work)/"case.json", Path(work)/"res.json"
        case.write_text(json.dumps(cfg))
        result = subprocess.run([sys.executable, "-B", "frame_noise.py", str(case), "--output", str(output)], capture_output=True, text=True)
        print(cfg, "exit", result.returncode, result.stdout, result.stderr.strip())
        return (json.loads(output.read_text()) if output.exists() else None), result.returncode

print(sys.version, "NumPy", np.__version__, "SciPy", scipy.__version__)
n, m, h, f = 30, 5, 3, .03
cfg = dict(samples=n, length=m, hops=[h], hann_floors=[f], seed=2319, trials=1600)
data, code = replay(cfg)
assert not code
w = f + (1 - np.cos(2*np.pi*np.arange(m)/m)) / 2
w *= math.sqrt(m)/np.linalg.norm(w)
A = np.vstack([dft(m, scale="sqrtn") @ np.diag(w) @ np.eye(n)[(np.arange(m)+p) % n] for p in range(0,n,h)])
s = svdvals(A)
pred = (np.sqrt((1/s**2).sum()/A.shape[0]), 1/s.min(), np.sqrt((1/s**2).mean()))
row = data["cases"][1]
got = row["white_predicted_rms"],row["worst_observed"],row["per_coefficient_sigma_rms"]
print("shape",A.shape,"singular-spectrum predictions",pred,"product",got)
assert np.allclose(got,pred, rtol=1e-11,atol=1e-13)
for f in (0.0, 1e-210, 1e-155):
    cfg=dict(samples=8,length=8,hops=[8],hann_floors=[f],trials=128,seed=3)
    result, code = replay(cfg)
    w = np.sin(np.pi*np.arange(8)/8)**2 + f
    w *= math.sqrt(8)/np.linalg.norm(w)
    coeff = dft(8,scale="sqrtn")[:,0] * w[0]
    print("independent impulse nonzero coeffs",np.count_nonzero(coeff),"max_abs",np.max(abs(coeff)),"stable norm",math.hypot(*abs(coeff)))
    if f: print("independent worst=1/w_min",1/w[0])
    print("reported", None if result is None else {k:result["cases"][1].get(k) for k in ["status","passed","null_coeff_norm"]})
