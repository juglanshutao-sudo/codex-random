"""Run from frozen frame_noise.py directory. The dense matrix is built without the product's window or indices."""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np
import scipy
from scipy.linalg import dft, svdvals
print("numpy",np.__version__,"scipy",scipy.__version__)
def invoke(design, name):
    inp=Path("review-"+name+".json")
    out=Path("review-"+name+"-out.json")
    inp.write_text(json.dumps(design))
    res=subprocess.run([sys.executable,'-B','frame_noise.py',str(inp),'--output',str(out)],capture_output=True,text=True)
    print(name,json.dumps(design,sort_keys=True),"rc",res.returncode, res.stdout.strip(),res.stderr.strip(),sep="\n")
    return res, json.loads(out.read_text()) if out.exists() else None
n,l,h=24,7,6
design=dict(samples=n,length=l,hops=[h],hann_floors=[0.03],trials=2000,seed=144)
res, data=invoke(design,"uneven")
assert res.returncode==0
for r in data['cases']:
    w0=(np.ones(l) if r['floor'] is None else r['floor']+np.hanning(l+1)[:-1])
    w=w0*math.sqrt(l)/np.linalg.norm(w0)
    ft=dft(l,scale='sqrtn')
    a=np.vstack([ft @ np.diag(w) @ np.roll(np.eye(n),-start,axis=0)[:l] for start in range(0,n,h)])
    s=svdvals(a)
    sigma2=(1/s)**2
    k=a.shape[0]
    expectation=sigma2.sum()/k
    exact_se=np.sqrt((np.square(sigma2).sum()-sigma2.sum()**2/k)/(k*(k+1)*design['trials']))
    zscore=(r['white_observed_rms']**2-expectation)/exact_se
    print("matrix",a.shape,"window",r['window'],"SVD bound",1/s[-1],"oracle sphere energy",expectation,"theory SE",exact_se,"z",zscore)
    assert np.isclose(r['worst_predicted'],1/s[-1],rtol=1e-12)
    assert np.isclose(r['white_predicted_rms']**2,expectation,rtol=1e-12)
    assert abs(zscore)<5
for f in [0.0,1e-200]:
    res, out=invoke(dict(samples=8,length=8,hops=[8],trials=50,seed=1,hann_floors=[f]),str(f))
    w0=np.hanning(9)[:-1]+f
    w=w0*np.sqrt(8)/np.linalg.norm(w0)
    # All eight analytical DFT coefficient magnitudes equal w[0]/sqrt(8).
    coeff=w[0]/math.sqrt(8)
    print("independent each coefficient magnitude",repr(float(coeff)),"norm via hypot",math.hypot(*[coeff]*8),
          "reported", {k:out["cases"][1].get(k) for k in ["status","passed","d_min","null_coeff_norm"]} if out else None)
    if f>0: assert coeff>0
