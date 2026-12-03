"""Black-box V4 review. Run with the directory containing closure.py."""
import csv
import itertools
import json
import math
import subprocess
import sys
import tempfile
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path

root = Path(sys.argv[1]).resolve()
names = ['a','b','c','d']

def rat(s):
    return F(Decimal(s))

def pearson(x, y, tol):
    for series, name in ((x,'a'),(y,'b')):
        spread = max(series)-min(series)
        if spread == 0:
            return 'constant:'+name, None
        if spread <= max(series)*tol:
            return 'near_constant:'+name, None
    # Pairwise-difference identity avoids subtracting a rounded sample mean.
    pairs = list(itertools.combinations(range(len(x)), 2))
    dx = [x[i]-x[j] for i,j in pairs]
    dy = [y[i]-y[j] for i,j in pairs]
    cross = sum(a*b for a,b in zip(dx,dy))
    rr = cross**2/(sum(v*v for v in dx)*sum(v*v for v in dy))
    return 'defined', math.copysign(math.sqrt(float(rr)), -1 if cross<0 else 1)

def check(path, name, rows, scales, tol):
    with path.open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['sample',*names])
        writer.writerows([[str(i),*row] for i,row in enumerate(rows)])
    cmd=[sys.executable,'-B',str(root/'closure.py'),str(path),'--pair','a','b','--tol',tol,
         '--keep','a','b','c','--keep','a','b','d','--keep','a','b','--scales',*scales]
    doc=json.loads(subprocess.check_output(cmd))
    data=[list(map(rat,row)) for row in rows]
    # Normalize each ratio by the first one, then use pairwise log differences for sample variance.
    # This avoids subtracting two absolute logs close to +/-11500.
    qref=data[0][0]/data[0][1]
    with localcontext() as ctx:
        ctx.prec=175
        quotients=[a/b/qref for a,b,*_ in data]
        logs=[(Decimal(q.numerator)/Decimal(q.denominator)).ln() for q in quotients]
        target=float(sum((a-b)**2 for a,b in itertools.combinations(logs,2))/(len(logs)*(len(logs)-1)))
    assert math.isclose(doc['raw_log_difference_vlr'],target,rel_tol=1e-14)
    statuses=[]
    for view in doc['views']:
        idx=[names.index(k) for k in view['keep']]
        totals=[sum(row[i] for i in idx) for row in data]
        assert [rat(row['denominator']) for row in view['rows']]==totals
        x=[r[0]/t for r,t in zip(data,totals)];y=[r[1]/t for r,t in zip(data,totals)]
        status,val=pearson(x,y,rat(tol))
        for field in ('pearson','scaled_pearson'):
            got=view[field]
            assert status==got['status'],(name,status,got)
            if val is None: assert got['value'] is None
            else: assert math.isclose(val,got['value'],rel_tol=1e-14,abs_tol=1e-15)
        for field in ('vlr','scaled_vlr'):
            assert math.isclose(view[field],target,rel_tol=1e-14)
        statuses.append((status,val))
    print(name,'full=',statuses[0], 'views=',len(statuses),'vlr=',target)

with tempfile.TemporaryDirectory() as t:
    path=Path(t)/'review.csv'
    weights=['1e5000','7e-5000','3','9e400']
    rows=[['1e5000',str(b)+'e-5000',str(c)+'e-5000',str(d)+'e-5000']
          for b,c,d in [(1,7,1),(9,2,3),(4,13,9),(8,1,7)]]
    check(path,'extreme4',rows,weights,'0')
    check(path,'reordered',rows[::-1],weights[::-1],'0')
    check(path,'near_default',rows,weights,'1e-12')
    swap=[[b,a,c,d] for a,b,c,d in rows]
    check(path,'axis_swapped',swap,weights,'0')
    exact=[['1','2','5e-5000','3e5000'],['3','6','7e-5000','4e5000'],
           ['5','10','1e-5000','8e5000'],['7','14','9e-5000','1e5000']]
    check(path,'strict_half',exact,weights,'0')
    changed=[r.copy() for r in exact];changed[-1][1]='14.000000000000000000000000000001'
    check(path,'neighbor_half',changed,weights,'0')
