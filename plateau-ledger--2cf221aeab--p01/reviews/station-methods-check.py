import csv,itertools,math,random,subprocess,sys,json,tempfile
from functools import lru_cache
from fractions import Fraction as F
from pathlib import Path
from influence import stations, ranking, winners
T=F(1,10**12)
@lru_cache(None)
def exact_fit(ys,ws):
 # Pointwise max of left endpoints' minima over right endpoints.
 means={(a,b):sum(ws[k]*ys[k] for k in range(a,b+1))/sum(ws[a:b+1]) for a in range(len(ys)) for b in range(a,len(ys))}
 return [max(min(means[a,b] for b in range(i,len(ys))) for a in range(i+1)) for i in range(len(ys))]
@lru_cache(None)
def constrained(ys,ws,low,high):
 if not ys:return []
 best=None
 for mask in range(1<<(len(ys)-1)):
  cuts=[0]+[j for j in range(1,len(ys)) if mask&(1<<(j-1))]+[len(ys)]
  pred=[]
  for a,b in zip(cuts,cuts[1:]):
   mu=sum(ws[j]*ys[j] for j in range(a,b))/sum(ws[a:b])
   if low is not None: mu=max(low,mu)
   if high is not None: mu=min(high,mu)
   pred.extend([mu]*(b-a))
  if any(x>y for x,y in zip(pred,pred[1:])):continue
  loss=sum(w*(x-y)**2 for w,x,y in zip(ws,ys,pred))
  if best is None or loss<best[0]:best=loss,pred
 return best[1]
def expected(ys,ws):
 full=exact_fit(ys,ws); n=len(ys); rr=[]
 for d in range(n):
  idx=[j for j in range(n) if j!=d]
  eq=[j for j in range(n) if full[j]==full[d]]; lo,hi=min(eq),max(eq)
  inner=[j for j in eq if j!=d]
  get=lambda vs,js:tuple(vs[j] for j in js)
  g=exact_fit(get(ys,idx),get(ws,idx)); f=get(full,idx)
  sub=constrained(get(ys,inner),get(ws,inner),full[lo-1] if lo else None,full[hi+1] if hi+1<n else None)
  loc=full.copy()
  for j,y in zip(inner,sub):loc[j]=y
  l=get(loc,idx); changed=[j for j,a,b in zip(idx,f,g) if a!=b]
  s=max(abs(a-b) for a,b in zip(f,g)); ls=max(abs(a-b) for a,b in zip(f,l)); err=max(abs(a-b) for a,b in zip(g,l))
  rr.append((d,(lo,hi),tuple(idx),f,tuple(g),l,s,ls,err,sum(j not in eq for j in changed),max((abs(d-j) for j in changed),default=0)))
 return rr
files=Path('evidence/influence')
def unpack(row,k):return tuple(map(F,row[k].split('|')))
casefile=iter(csv.DictReader((files/'cases.csv').open()));rankfile=iter(csv.DictReader((files/'rankings.csv').open()))
worst=0; outr=no=sets=cases=0
for ws in ((1,)*5,(1,3,2,4,1)):
 for raw in itertools.product((-2,0,3),repeat=5):
  vals=tuple(map(F,raw));rr=expected(vals,ws);winnersets=[]
  for r in rr:
   c=next(casefile)
   assert unpack(c,'weights')==ws and unpack(c,'responses')==vals
   got=(int(c['delete']),*(unpack(c,k) for k in ('original_pool','survivor_indices','full_before','full_after','local_after')),*(F(c[k]) for k in ('exact_score','local_score','maximum_error','outside','radius')))
   assert got==r,(got,r)
   cases+=1;worst=max(worst,r[8]);outr+=r[9]>0;no+=r[6]==0
  cr=next(rankfile)
  for col,k in [('full_winners',6),('local_winners',7)]:
   top=max(x[k] for x in rr);win=tuple(x[0] for x in rr if top-x[k]<=T);assert win==unpack(cr,col);winnersets.append(win)
  sets+=winnersets[0]!=winnersets[1]
assert next(casefile,None) is next(rankfile,None) is None
print('panel cases/escapes/no-change/ranking differences/max error:',cases,outr,no,sets,worst)
# Directly exercise mixed-valued duplicate groups through the public CLI.
rng=random.Random(1122); checked=0
with tempfile.TemporaryDirectory() as td:
 path=Path(td)/'groups.csv'
 for run in range(32):
  n=rng.randrange(2,9);xs=sorted(rng.sample(range(-90,200),n))
  groups=[[rng.randrange(-21,22)/8 for j in range(rng.randrange(1,6))] for i in xs]
  pairs=[(x,y) for x,ys in zip(xs,groups) for y in ys];rng.shuffle(pairs)
  with path.open('w') as f:
   w=csv.writer(f);w.writerows([('x','y'),*pairs])
  ws=tuple(map(len,groups));ys=tuple(sum(map(F,g))/len(g) for g in groups);rr=expected(ys,ws)
  cmd=[sys.executable,'ledger.py','influence',str(path)]
  out=json.loads(subprocess.check_output(cmd))['ranking']
  order=sorted(rr,key=lambda z:(-z[6],xs[z[0]]));top=max(r[6] for r in rr)
  for r,c in zip(order,out):
   d=r[0]; assert [c['deleted'],c['removed_observations'],c['maximum_displacement'],c['outside_original_pool'],c['furthest_steps'],c['local_maximum_error'],c['maximum_within_tolerance']]==[xs[d],ws[d],float(r[6]),r[9],r[10],float(r[8]),top-r[6]<=T]
   for j,f,g,l,s in zip(r[2],r[3],r[4],r[5],c['survivors']):
    assert [s['x'],s['before'],s['after'],s['local'],s['signed_change']]==[xs[j],float(f),float(g),float(l),float(g-f)]
   checked+=1
 print('random public CLI checks (32 datasets) deletions:',checked)
 for val in (math.nextafter(6e-12,0),math.nextafter(6e-12,math.inf)):
  path.write_text(f'x,y\n0,{val!r}\n1,0\n2,0\n')
  out=json.loads(subprocess.check_output(cmd))['ranking']; expected_count=3 if F(val)/6<=T else 1
  print('boundary y, flag count',val,sum(row['maximum_within_tolerance'] for row in out));assert sum(row['maximum_within_tolerance'] for row in out)==expected_count
 assert winners([{'i':0,'score':T},{'i':1,'score':F(0)}],'score')==[0,1]
 e=math.ulp(0.0);path.write_text(f'x,y\n0,{e}\n1,0\n2,0\n')
 out=json.loads(subprocess.check_output(cmd))['ranking'];assert F(out[0]['maximum_displacement'])==F(e)/3
 print('subnormal nonzero score as exact string:',isinstance(out[0]['maximum_displacement'],str))
