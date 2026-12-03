from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import combinations,product
from fractions import Fraction as F
from decimal import Decimal
from random import Random
from math import prod
import sys,subprocess,json
def run(*args,code=0):
 p=subprocess.run([sys.executable,'cli.py',*map(str,args)],text=True,capture_output=True)
 assert p.returncode==code,(p.returncode,p.stderr);return p.stdout if code==0 else p.stderr
def profiles(axes,end,dim):
 def size(a):return prod(dim[x] for x in a)
 def visit(active,cost,peak):
  if len(active)==1:yield cost,peak;return
  for a,b in combinations(range(len(active)),2):
   other=[x for i,x in enumerate(active) if i not in (a,b)];u=active[a]|active[b]
   keep=u.intersection(set(end).union(*other));o,r=size(keep),size(u-keep)
   yield from visit(other+[keep],cost+o*(r+max(0,r-1)),max(peak,o if other else 0))
 return list(visit(list(map(set,axes)),0,0))
def reference(axes,target,dim,values):
 out={}
 for z in product(*(range(dim[k]) for k in dim)):
  coord=dict(zip(dim,z));v=1
  for a,vals in zip(axes,values):
   offset=0
   for k in a: offset=offset*dim[k]+coord[k]
   v*=vals[offset]
  i=tuple(coord[k] for k in target);out[i]=out.get(i,0)+v
 return [out.get(i,0) for i in product(*(range(dim[k]) for k in target))]
with TemporaryDirectory() as t:
 d=Path(t);f=d/'in.json';c=d/'cert.json'
 # Base case of prior review, new larger integer and a 4,481-digit denominator.
 for n,e,den in [(32,140,False),(17,301,False),(32,140,True)]:
  factor=('1/'+'1'+'0'*e) if den else 10**e
  inp={'expression':','.join(['']*n)+'->','operands':[{'shape':[],'values':[factor]}]*n}
  f.write_text(json.dumps(inp));raw=run('compare',f,'--json');c.write_text(raw);assert run('verify',f,c)
  result=json.loads(raw)['result']['values'][0];want=('1/' if den else '')+'1'+'0'*(e*n)
  assert result==want
  f.write_text(json.dumps({'expression':'->','operands':[{'shape':[],'values':[result]}]}))
  assert json.loads(run('optimize',f,'--json'))['result']['values']==[result]
  print('wide',n,e,'denominator' if den else 'integer',e*n+1,'digits; replay + reuse ok')
 # Generate a genuine format-1 certificate with the historical executable.
 old='/tmp/replay-second/contraction-ledger--2a9598--p16/cli.py'
 f.write_text(json.dumps({'expression':',,,->','operands':[{'shape':[],'values':[10**200]}]*4}))
 c.write_bytes(subprocess.check_output([sys.executable,old,'compare',str(f),'--json']))
 v=json.loads(c.read_text())['result']['values'][0];assert type(v)==int and len(str(v))==801 and run('verify',f,c)
 print('true V1 bare 801-digit result replayed')
 rng=Random(1127)
 cases=[(['ab','bc','cd','de','ef'],'af',dict(zip('abcdef',[5,9,3,4,8,2]))),(['iij','jk','j','kl',''],'li',dict(i=2,j=3,k=4,l=2)),(['ab','bc','cd','de'],'ae',dict(a=2,b=0,c=3,d=2,e=2))]
 for axes,end,dims in cases:
  plans=profiles(axes,end,dims);vals=[[rng.randrange(-3,4) for _ in range(prod(dims[a] for a in axes_i))] for axes_i in axes]
  f.write_text(json.dumps({'expression':','.join(axes)+'->'+end,'operands':[{'shape':[dims[x] for x in a],'values':v} for a,v in zip(axes,vals)]}))
  expected=reference(axes,end,dims,vals)
  peaks=sorted({p for _,p in plans})
  budgets=sorted({0,*[b for p in peaks for b in (p-1,p) if b>=0]})+[None]
  seen=set();unf=0
  for cap in budgets:
   feasible=[(v,w) for v,w in plans if cap is None or w<=cap]
   args=['optimize',f,'--json']+(['--max-intermediate',cap] if cap is not None else [])
   if not feasible:run(*args,code=2);unf+=1;continue
   opt=min(feasible);raw=run(*args);c.write_text(raw);res=json.loads(raw)
   assert (res['optimizer']['operations'],res['optimizer']['peak_intermediate'])==opt and res['result']['values']==expected
   assert run('verify',f,c);seen.add(opt)
  print(','.join(axes),'complete schedules',len(plans),'budget queries',len(budgets),'infeasible',unf,'distinct optimum',sorted(seen))
  if cases[0][0]==axes:
   obj=json.loads(c.read_text());obj['optimizer']['operations']+=1;c.write_text(json.dumps(obj))
   print('forged optimizer cost:',run('verify',f,c,code=2).strip())
