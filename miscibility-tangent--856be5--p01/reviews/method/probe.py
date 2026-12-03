"""Pass the reviewed product directory as the first argument."""
import sys, math, json
from decimal import Decimal, getcontext
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from thermo import Hull
import numpy as np
getcontext().prec=55
for chi in (1.9,2,2.0000001,2.01,2.5,3.5,10,30):
    m=Hull(chi,51)
    if not m.ref:
        print("negative control",chi,m.summary()["grid_status"])
        continue
    lo=Decimal('1e-25')
    hi=Decimal(str(m.ref.spinodal))
    C=Decimal.from_float(float(chi))
    for _ in range(160):
        x=(lo+hi)/2
        if (x/(1-x)).ln()+C*(1-2*x)>0:hi=x
        else:lo=x
    print("root",chi,"absolute error",float(abs((hi+lo)/2-Decimal.from_float(m.ref.binodal))))
    for endpoint in (m.ref.binodal,1-m.ref.binodal):
        x=float(np.nextafter(endpoint,.5))
        q=m.bulk(x)['continuous']
        print("inside",repr(x),"gain",q['gain'],"phases",q['phases'])
# At x=0 and 1 the unmixed energy is zero; at 0.5 it is also zero here.
for chi in (4*math.log(2)-1e-12,4*math.log(2),4*math.log(2)+1e-12):
    h=Hull(chi,3)
    print("critical three-node grid",chi,h.summary()["grid_status"],
          h.gap, h.energy.tolist(), h.bulk(.5)["grid"]["phases"])
