"""Run against an extracted P02 V1 directory. Output evaluation JSON on stdout."""
import csv
import gzip
import io
import json
from pathlib import Path
from statistics import NormalDist
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

root = Path(sys.argv[1]).resolve()
boundaries = []
for pair in [(".1",".3"),("10.1","10.3"),(".1",".29999999999999"),(".1",".30000000000001")]:
    with TemporaryDirectory() as folder:
        p = Path(folder)/"pair.csv"
        p.write_text(f"lab,value\nA,{pair[0]}\nB,{pair[1]}\n")
        cp = subprocess.run([sys.executable,"consensus.py",p,"--scale",".1","--threshold","2"],
                            cwd=root, capture_output=True, text=True, check=True)
        boundaries.append(dict(inputs=pair,rows=list(csv.DictReader(io.StringIO(cp.stdout)))))
with gzip.open(root/"evidence/v1/study/noise.npy.gz","rb") as f:
    noise = np.load(f, allow_pickle=False)
n = 5
threshold_in = NormalDist().inv_cdf(.975)*np.sqrt((n-1)/n)
threshold_out = NormalDist().inv_cdf(.975)*np.sqrt(n/(n-1))
calibration = []
for k in [0,1,2,5]:
    x = noise[:, :5].copy()
    x[:,:k] += 2.5
    self_flags = np.abs(x-x.mean(axis=1, keepdims=True)) >= threshold_in
    peer = np.column_stack([np.delete(x, i, axis=1).mean(axis=1) for i in range(n)])
    peer_flags = np.abs(x-peer) >= threshold_out
    calibration.append(dict(k=k,threshold_in=threshold_in,threshold_out=threshold_out,
                            flags_disagree=int((self_flags!=peer_flags).sum()),
                            comparisons=int(x.size),
                            null_false_alarm=float(self_flags[:,k:].mean()) if k<n else None,
                            miss=float((~self_flags[:,:k]).mean()) if k else None))
print(json.dumps(dict(boundaries=boundaries,calibration=calibration),indent=2))
