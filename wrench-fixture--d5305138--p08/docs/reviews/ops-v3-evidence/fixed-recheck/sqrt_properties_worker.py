
from pathlib import Path
from fractions import Fraction as F
from datetime import datetime,timezone
import json,math,random,struct,sys,time
from wrench_fixture.certified import _sqrt_upper
root=Path(sys.argv[1]);rows=[];rng=random.Random(808001)
xs=[0.,math.ulp(0.),2*math.ulp(0.),sys.float_info.min,math.nextafter(sys.float_info.min,0),1e-300,1e-200,1e-100,1.,2.,1e100,1e200,sys.float_info.max]
xs += [struct.unpack('>d',struct.pack('>Q',rng.randrange(1,0x7fefffffffffffff)))[0] for _ in range(128)]
inputs=[]
for x in xs:
 q=F.from_float(x)**2;inputs.append(('exact-float-square',q,x))
 if x and math.isfinite(math.nextafter(x,math.inf)):
  y=math.nextafter(x,math.inf);inputs.append(('strict-between-adjacent-squares',(q+F.from_float(y)**2)/2,y))
inputs += [('below-minimum-positive-root',F.from_float(math.ulp(0.))**2/16,math.ulp(0.)),('irrational-sqrt-two',F(2),None),('overflowing-intermediate-square',F(10)**400,None)]
for name,q,known in inputs:
 t=time.perf_counter();r=_sqrt_upper(q);elapsed=time.perf_counter()-t
 assert math.isfinite(r) and r>=0
 assert F.from_float(r)**2>=q,(name,str(q),r)
 if r:assert F.from_float(math.nextafter(r,-math.inf))**2<q,(name,str(q),r)
 if known is not None:assert r==known,(name,r,known)
 rows.append(dict(case=name,exact_squared_value=str(q),upward_root=r,seconds=elapsed))
out=dict(reviewer='/root/review_ops',checks=len(rows),max_call_seconds=max(x['seconds'] for x in rows),
 completed_utc=datetime.now(timezone.utc).isoformat(),definition='r^2 >= q and previous finite float squared < q',outcome='pass',rows=rows)
(root/'sqrt-properties.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='rows'},indent=2))
