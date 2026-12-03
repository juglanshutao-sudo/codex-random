from copy import deepcopy
from fractions import Fraction as Q
from itertools import product
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'P13'))
from support import setup,cli,save

here=Path(__file__).resolve().parent
src=setup(here)

def lagrange(a,k):
    # Lagrange inversion: g_k = [t^(k−1)](f(t)/t)^(-k) / k.
    # Negative binomial expansion; direct product over ordered exponent sequences.
    if k==1:
        return 1/a[1]
    value=Q(0)
    def partitions(total, max_parts, parts=()):
        if total==0:
            yield parts
        elif max_parts:
            for exponent in range(1,min(total,len(a)-2)+1):
                yield from partitions(total-exponent,max_parts-1,parts+(exponent,))
    for powers in partitions(k-1,k-1):
        j=len(powers)
        value+=(-1)**j*math.comb(k+j-1,j)*math.prod(a[i+1]/a[1] for i in powers)
    return value/(k*a[1]**k)

with TemporaryDirectory(dir=here) as folder:
    p=Path(folder)/'case.json'; q=Path(folder)/'certificate.json'
    def run(spec):
        save(p,spec);r=cli(src,'series.py','run',p,'--json'); assert r.returncode==0; return json.loads(r.stdout)
    spec={'operation':'revert','f':{'precision':11,'coefficients':[0,'-3/2','2/5',0,-2]}}
    a=list(map(Q,spec['f']['coefficients'])); report=run(spec);save(q,report)
    wanted=['0']+[str(lagrange(a,k)) for k in range(1,11)]
    print('case',json.dumps(spec),'Lagrange oracle',wanted);print('CLI',json.dumps(report)); assert report['coefficients']==wanted
    r=cli(src,'series.py','verify',p,q);print(r.stdout);assert r.returncode==0
    for field in ('known','linear','coefficient','degree','target','g_of_f','f_of_g'):
        b=deepcopy(report)
        if field in ('g_of_f','f_of_g'): b[field][-1]='17'
        else:b['steps'][6][field]=17
        print('damage',field);save(q,b);assert cli(src,'series.py','verify',p,q).returncode==2
    save(q,report); data=q.read_text().replace('"known": "0"','"known": "999", "known": "0"',1);q.write_text(data)
    r=cli(src,'series.py','verify',p,q);print('duplicate degree-1 known (999 then 0)',r.stdout.strip(),r.returncode)
    values=dict(add=['-3/2','-5/4','1/2'],subtract=['-3/2','5/4','1/6'],multiply=['0','15/8','-1/4'],compose=['-3/2','0','25/48'])
    for op,expected in values.items():
        spec={'operation':op,'precision':3,'f':{'precision':4,'coefficients':['-3/2',0,'1/3']},'g':{'precision':3,'coefficients':[0,'-5/4','1/6']}}
        obj=run(spec);print(op,'coefficients',obj['coefficients'],'by hand',expected);assert obj['coefficients']==expected
    unit={'operation':'reciprocal','f':{'precision':7,'coefficients':['2/3','-1/5']}}
    rep=run(unit);save(q,rep); expected=[str(Q(3,2)*Q(3,10)**i) for i in range(7)]; assert rep['coefficients']==expected
    print('reciprocal: geometric coefficients',expected, 'claimed product',rep['f_times_g']); r=cli(src,'series.py','verify',p,q);print('verify reciprocal exit',r.returncode,r.stdout.strip())
    for bad in ({'operation':'revert','f':{'precision':3,'coefficients':[0,0,1]}},{'operation':'compose','f':{'precision':2,'coefficients':[0,1]},'g':{'precision':3,'coefficients':[1]}},{'operation':'multiply','precision':5,'f':{'precision':2,'coefficients':[1]},'g':{'precision':3,'coefficients':[1]}}):
        save(p,bad);assert cli(src,'series.py','run',p).returncode==2
    print('all independent coefficient checks passed')
