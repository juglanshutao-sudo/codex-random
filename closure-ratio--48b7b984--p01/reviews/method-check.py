"""Run with the reviewed project directory as the sole argument."""
import json
import statistics
import subprocess
import sys
import tempfile
from fractions import Fraction
from math import log, sqrt
from pathlib import Path

root = Path(sys.argv[1]).resolve()
tool = root / 'closure.py'

def run(table, *more):
    proc = subprocess.run([sys.executable, str(tool), str(table), '--pair', 'a', 'b', *more],
                          check=True, capture_output=True, text=True)
    return json.loads(proc.stdout)

def save(path, rows):
    path.write_text("sample,a,b,c,d\n" + "".join(
        f"{i}," + ",".join(map(str,row)) + "\n" for i,row in enumerate(rows)))

def correlation(rows, idx):
    xy = [(Fraction(row[0], sum(row[i] for i in idx)),Fraction(row[1],sum(row[i] for i in idx))) for row in rows]
    x,y=zip(*xy)
    cov=(sum(a*b for a,b in xy)-sum(x)*sum(y)/len(x))/(len(x)-1)
    return float(cov) / sqrt(statistics.variance(x)*statistics.variance(y))

with tempfile.TemporaryDirectory() as temp:
    path=Path(temp)/'table.csv'
    for d in (2,14,15,49,50,160):
        rows=[(a,b,c,v) for v in (2,d) for a,b,c in [(2,5,3),(3,3,4),(4,2,4)]]
        save(path,rows)
        v=run(path,'--keep','a','b','c')['views']
        ref=[correlation(rows,idx) for idx in ((0,1,2,3),(0,1,2))]
        raw=statistics.variance(log(a)-log(b) for a,b,*_ in rows)
        err=max(abs(view['vlr']-raw) for view in v)
        assert err<1e-13 and all(abs(row['pearson']['value']-x)<1e-14 for row,x in zip(v,ref))
        print(f"k={d} full={ref[0]:.9f} kept={ref[1]:.9f} VLR={raw:.12f} max_VLR_error={err:.1e}")
    rows=[(1,2,1,2),(3,6,4,4),(5,10,2,1)]
    save(path,rows)
    p=run(path)
    print('exact proportions', [str(Fraction(a,b)) for a,b,*_ in rows],
          'raw_log_difference_vlr',p['raw_log_difference_vlr'],'full_vlr',p['views'][0]['vlr'])
    # This second witness prevents treating a tolerance clamp as an exact fix.
    path.write_text("sample,a,b,c,d\nr1,1,2,1,2\nr2,3,6,4,4\nr3,5,10.000000000000000000000000000001,2,1\n")
    p=run(path)
    print('near-proportional raw_log_difference_vlr',p['raw_log_difference_vlr'],'full_vlr',p['views'][0]['vlr'])
