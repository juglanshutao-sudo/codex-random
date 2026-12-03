"""From project root: independently classify ratios with analytic tail summation."""
import json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
from scipy.special import zeta
from scipy.optimize import brentq
def coefficient(r):
    # Sum constant terms for every odd integer exactly via zeta(5); exponentially small remainder.
    rem=sum(2/(math.exp(k*math.pi*r)+1)/k**5 for k in range(1,7,2) if k*math.pi*r<700)
    rem+=sum(2/(math.exp(k*math.pi*r)+1)/k**5 for k in range(7,35,2) if k*math.pi*r<700)
    return (192/math.pi**5)*((1-2**-5)*zeta(5,1)-rem)
for pct,torque in [(5,-2),(.002,1),(.000001,1),(125,0)]:
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable,'cli.py','sweep','--out',d,'--torque-nm',str(torque),'--tolerance-pct',str(pct)],stdout=subprocess.DEVNULL,check=True)
        report=json.loads((Path(d)/'tolerance.json').read_text())
        for method,by in report['methods'].items():
            for obs,details in by.items():
                if obs=='twist' and torque==0:
                    assert details['status']=='undefined_zero_torque';continue
                def gap(r):
                    ratio=(r-(.63 if method=='green_eq10' else 0))/(r-coefficient(r))
                    return abs((ratio if obs=='J' else 1/ratio)-1)-pct/100
                inside=details['within_intervals']
                for x in np.linspace(1,32,7001):
                    agree=any(lo<=x<=hi for lo,hi in inside)==(gap(x)<=0)
                    assert agree,(x,gap(x),details)
                for crossing in details['crossings']:
                    lo,hi=crossing['bracket']
                    assert gap(lo)*gap(hi)<=0,(gap(lo),gap(hi))
                print(pct,torque,method,obs,'crossings',len(details['crossings']),'intervals',inside)
