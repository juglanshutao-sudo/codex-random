import random,json,subprocess,sys,tempfile
from pathlib import Path
temp=Path(tempfile.mkdtemp());rng=random.Random(94015)
def reference(req,cost,prefer):
 pending=list(enumerate(req));t=0;row=None;res=[]
 while pending:
  t=max(t,min(x['arrival'] for _,x in pending))
  ready=sorted(((i,r) for i,r in pending if r['arrival']<=t),key=lambda p:(prefer and p[1]['row']!=row,p[1]['arrival'],p[0]))
  i,r=ready[0];pending.remove((i,r))
  start=t;t+=cost['RD']+(row!=r['row'])*(cost['ACT']+(row is not None)*cost['PRE'])
  res.append((r['id'],start,t));row=r['row']
 return res
def trial(req,cost):
 path=temp/'in.json';track=temp/'trace.json'
 path.write_text(json.dumps(dict(costs=cost,requests=req)))
 proc=subprocess.run([sys.executable,'-B','clock.py',str(path),'--json'],check=True,text=True,capture_output=True)
 track.write_text(proc.stdout);report=json.loads(track.read_text())
 for mode in ('fifo','hit_first'):
  actual=[(r['id'],r['start'],r['end']) for r in report[mode]['services']]
  assert actual==reference(req,cost,mode=='hit_first'),(req,cost,mode)
 return report
for i in range(45):
 cost=dict(ACT=rng.randint(1,5),PRE=rng.randint(1,5),RD=rng.randint(1,4))
 req=[dict(id=f'r{j}',arrival=rng.randint(0,15),row=rng.choice('ABC')) for j in range(rng.randint(2,11))]
 trial(req,cost)
print('45 inputs with fixed seed 94015; 90 complete service orders and endpoints agree')
cost=dict(ACT=2,PRE=2,RD=1)
for i in range(100000):
 req=[dict(id=f'r{j}',arrival=rng.randint(0,28),row=rng.choice('ABC')) for j in range(7)]
 f=reference(req,cost,False);h=reference(req,cost,True)
 rows={x['id']:x['row'] for x in req}
 def hits(order):return sum(rows[a[0]]==rows[b[0]] for a,b in zip(order,order[1:]))
 if h[-1][-1]>f[-1][-1] and hits(h)>hits(f):
  actual=trial(req,cost);print('later hit-first finish',req,'fifo',f,'hit_first',h)
  break
else: raise AssertionError('no counterexample')
p=subprocess.run([sys.executable,'-B','tickcheck.py',str(temp/'in.json'),str(temp/'trace.json')],capture_output=True,text=True);assert p.returncode==0
actual['hit_first']['commands'][0]['end']+=1;(temp/'bad.json').write_text(json.dumps(actual))
p=subprocess.run([sys.executable,'-B','tickcheck.py',str(temp/'in.json'),str(temp/'bad.json')],capture_output=True,text=True);assert p.returncode==2;print('modified trace rejected',p.stderr.strip())
