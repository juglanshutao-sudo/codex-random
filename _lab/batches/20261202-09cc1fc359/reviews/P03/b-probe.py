"""Recompute primary statistics without the package scorer and test the archive audit."""
import csv
import gzip
import json
import math
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

base=Path('results/full')
oracles=json.loads((base/'oracles.json').read_text())
scores={}
for r in oracles:
    prob=r['probabilities']
    scores[r['n'],r['curve']]=[sum(p*math.prod(1-q for j,q in enumerate(prob[start:],start) if j!=i)
                                 for i,p in enumerate(prob[start:],start)) for start in range(len(prob))]
differences={}; maxerr=0; seen=set()
with gzip.open(base/'raw.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        n,name,m,rep=int(row['n']),row['curve'],int(row['m']),int(row['rep'])
        assert (n,name,m,rep) not in seen
        seen.add((n,name,m,rep))
        for policy in ('asls','pooled','empirical','position'):
            win=scores[n,name][int(row['t_'+policy])-1]
            maxerr=max(maxerr, abs(win-float(row['win_'+policy])))
        if n==48 and name in ('ramp','spike'):
            ds=differences.setdefault((name,m),[])
            ds.append(scores[n,name][int(row['t_pooled'])-1]-scores[n,name][int(row['t_position'])-1])
assert maxerr<1e-13
print('unique raw rows:',len(seen),'max absolute policy probability difference:',maxerr)
z=statistics.NormalDist().inv_cdf(1-.05/16)
for key,ds in sorted(differences.items()):
    mu=statistics.mean(ds); margin=z*statistics.stdev(ds)/math.sqrt(len(ds))
    print('primary',key,len(ds),'mean and corrected bounds, percentage points:',[round(100*x,6) for x in (mu,mu-margin,mu+margin)])
with tempfile.TemporaryDirectory() as out:
    root=Path(out)/'study'; shutil.copytree(base,root)
    file=root/'hypothesis.json'; report=json.loads(file.read_text())
    report['verdict']='no_directional_reversal';report['confirming_budgets']=[]
    file.write_text(json.dumps(report))
    proc=subprocess.run([sys.executable,'-B','audit_results.py',str(root)],text=True,capture_output=True)
    print('audit on contradictory primary verdict exit:',proc.returncode)
    print((proc.stderr or proc.stdout).strip()[-1000:])
