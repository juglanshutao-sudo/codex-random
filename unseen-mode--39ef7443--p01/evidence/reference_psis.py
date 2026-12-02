"""Optional: generate validation fixture using a separately installed arviz==0.21.0."""
import json
import arviz
import numpy as np

assert arviz.__version__ == "0.21.0"
result = {"source": "arviz.psislw (PyPI arviz==0.21.0, reff=1)", "cases": []}
for seed,n,scale in ((37,256,.4),(49,1024,1.1),(127,128,2.5)):
    v=np.random.default_rng(seed).normal(size=n)*scale
    out,k=arviz.psislw(v,reff=1)
    result["cases"].append(dict(seed=seed,n=n,scale=scale,k=float(k),every_13th_weight=np.exp(out)[::13].tolist()))
print(json.dumps(result,indent=2))
