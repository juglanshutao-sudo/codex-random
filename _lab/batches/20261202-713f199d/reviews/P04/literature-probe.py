"""Independent counterflow oracle using hyperbolic cotangent and 100-digit arithmetic."""
import math
import sys
from pathlib import Path
import mpmath as mp
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from capacity import evaluate, reference
mp.mp.dps=100
errors=[]
max_stable=mp.mpf(0)
max_reference=mp.mpf(0)
for ntu in [.1,.3,1.,3.,10.]:
    for k in range(4,53):
        cr=1-2.**(-k)
        n,c=mp.mpf(ntu),mp.mpf(cr)
        exact=2/(1+c+(1-c)*mp.coth(n*(1-c)/2))
        values=evaluate(ntu,cr)
        errors.append((abs(values['direct']-exact),ntu,k))
        max_stable=max(max_stable,abs(values['stable']-exact))
        max_reference=max(max_reference,abs(mp.mpf(str(reference(ntu,cr)))-exact))
print('245-point worst direct',tuple(str(v) for v in max(errors)))
print('245-point max stable',mp.nstr(max_stable,10),'max Decimal oracle discrepancy',mp.nstr(max_reference,10))
c=math.nextafter(1.,0.)
for n in (.3,.1,.01,1e-8):
    values=evaluate(n,c)
    truth=2/(1+mp.mpf(c)+(1-mp.mpf(c))*mp.coth(mp.mpf(n)*(1-mp.mpf(c))/2))
    print('adjacent below one',n,'direct',values['direct'],'stable',values['stable'],
          'direct relative error',mp.nstr(abs(values['direct']/truth-1),6))
