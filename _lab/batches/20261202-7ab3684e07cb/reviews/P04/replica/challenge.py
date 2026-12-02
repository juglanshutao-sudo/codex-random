"""Independent conversion to power coefficients via forward differences; Horner Q."""
from fractions import Fraction as F
from math import comb
from pathlib import Path
import csv
import json
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path.cwd()))
from ledger import point

count=0
for a in [F(1,16),F(15,16),F(5,11),F(100003,999983)]:
    for n in [1,6,13,20]:
        b=[F(float((-a)**(n-i)*(1-a)**i)) for i in range(n+1)]
        diffs=b[:]
        power=[]
        for i in range(n+1):
            power.append(comb(n,i)*diffs[0])
            diffs=[y-x for x,y in zip(diffs,diffs[1:])]
        for t in [0.,float(a),max(0.,float(a)-2**-13),1.]:
            q=F(0)
            for coeff in reversed(power):
                q=q*F(t)+coeff
            for m,res in point(a,n,t):
                assert res['q']==q and res['p']==(F(t)-a)**n
                assert res['storage']+res['evaluation']==res['total']==res['y']-res['p']
                count+=1
print('Exact power-basis Horner oracle passed method rows:',count)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    g=d/'grid.json'
    g.write_text(json.dumps({'roots':['1/2'],'degrees':[20],'exponents':[59,60]}))
    run=subprocess.run([sys.executable,'-B','ledger.py','sweep','--grid',str(g),'--out',str(d)],capture_output=True,text=True)
    print('custom grid exit',run.returncode,run.stdout)
    assert run.returncode==0
    r=json.loads((d/'summary.json').read_text())
    assert r['unique_points']==3 and r['points']==7
    with (d/'points.csv').open() as f:
        assert sum(int(row['duplicate']) for row in csv.DictReader(f))==8
args=[sys.executable,'-B','ledger.py','point','--root','1/3','--degree','20','--t-hex','0x0.0000000000001p-1022']
p=subprocess.run(args,capture_output=True,text=True)
print('point valid subnormal; bare Python:',args,'exit',p.returncode,'output bytes',len(p.stdout),'stderr',p.stderr.strip())
# Verification of cause: external conversion policy allows the same arithmetic.
p=subprocess.run([args[0],'-X','int_max_str_digits=30000',*args[1:]],capture_output=True,text=True)
print('point valid subnormal; extended conversion limit: exit',p.returncode,'output chars',len(p.stdout))
assert p.returncode==0 and 'direct' in json.loads(p.stdout)
