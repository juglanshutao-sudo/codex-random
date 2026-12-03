"""Run from P02 root. Independent NumPy difference estimators and paired interval."""
import csv
from pathlib import Path
import random
import subprocess
import sys
import tempfile

import numpy as np

rows = {int(r['seed']):r for r in csv.DictReader(open('evidence/run/profiles.csv')) if r['case']=='mid15'}
errors=[]; paired=[]
for seed,row in sorted(rows.items()):
    rng = random.Random(seed)
    z=np.array([rng.gauss(0,1) for _ in range(256)])
    scale=np.sqrt(1-.8**2)
    for i in range(1,len(z)):
        z[i]=.8*z[i-1]+scale*z[i]
    z[128]+=15
    lags=[]
    for h in range(1,13):
        d=z[h:]-z[:-h]; n=d.size
        lags.append([np.mean(d*d)/2,np.sqrt(np.abs(d)).mean()**4/(2*(.457+.494/n+.045/n**2))])
    scores=np.mean(np.abs(np.array(lags)-(1-.8**np.arange(1,13))[:,None]),axis=0)
    paired.append(scores)
    errors.extend(abs(scores-np.array([float(row['mae_m']),float(row['mae_ch'])])))
paired=np.array(paired)
stats=np.median(paired,axis=0)
idx=np.random.default_rng(77131).integers(len(paired),size=(4999,len(paired)))
bs=np.median(paired[idx],axis=1)
print('max per-profile discrepancy',max(errors),'medians',stats,'reduction',1-stats[1]/stats[0],'independent bootstrap',np.percentile(1-bs[:,1]/bs[:,0],[2.5,97.5]))
with tempfile.TemporaryDirectory() as tmp:
    inp=Path(tmp)/'rounded.csv'
    inp.write_text('value\n10000000000000000\n10000000000000002\n10000000000000004\n')
    cmd=[sys.executable,'-B','laglab.py','inspect',str(inp),'--start','0','--width','1','--shift','1','--lag','1']
    for args in [cmd,cmd+['--pairs-at','1']]:
        print(subprocess.check_output(args,text=True).strip())
