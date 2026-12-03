from fractions import Fraction as F
from pathlib import Path
import json,sys,subprocess,decimal,hashlib,tempfile
def call(which,*args):
 return json.loads(subprocess.check_output([sys.executable,'loadmix.py',which,*map(str,args)]))
with tempfile.TemporaryDirectory() as t:
 path=Path(t)/'p.json'
 spec=dict(light='1/1000000007',heavy='3/1000000007',odds_ratio='2',old_mix='1/2',new_mix='1/2',target_mix='1/2')
 path.write_text(json.dumps(spec))
 r=call('inspect',path,'--n',256);print('precision, Python decimal cap',sys.get_int_max_str_digits())
 for k,prob in r['sampling']['probabilities'].items():
  v=[F(*(int(decimal.Decimal(x)) for x in x.split('/'))) for x in prob.values()]
  assert all(0<=i<=1 for i in v) and sum(v)==1
  print(k,'sum 1, numerator/denominator max digits',max(len(y) for x in prob.values() for y in x.split('/')))
 # Fresh case, descending load risks, protective odds. Vertical slices partition rectangle at exact intersections.
 for scenario in [(F(4,5),F(1,5),F(2,3)),(F(1,5),F(4,5),F(3,2))]:
  a,b,o=scenario;u0,u1=F(1,4),F(4,5);v0,v1=F(1,8),F(2,3)
  path.write_text(json.dumps(spec|{'light':str(a),'heavy':str(b),'odds_ratio':str(o)}))
  r=call('envelope',path,'--old-range',u0,u1,'--new-range',v0,v1)
  A,B=(o*p/(1-p+o*p) for p in [a,b])
  threshold=lambda u:(a+(b-a)*u-A)/(B-A)
  xs=sorted({u0,u1}|{x for v in [v0,v1] if u0<(x:=(A+(B-A)*v-a)/(b-a))<u1})
  def length(u):
   clipped=min(v1,max(v0,threshold(u)))
   return clipped-v0 if A<B else v1-clipped
  area=sum((y-x)*(length(x)+length(y))/2 for x,y in zip(xs,xs[1:]))/((u1-u0)*(v1-v0))
  assert area==F(r['direction_share']['lower'])
  print('slice',scenario,'vertical breaks',list(map(str,xs)),'lower',area)
