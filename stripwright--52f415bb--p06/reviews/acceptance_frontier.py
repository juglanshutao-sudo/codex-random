import itertools,json,random,sys,subprocess
from pathlib import Path
work=Path(sys.argv[1]); work.mkdir(exist_ok=True); rng=random.Random(66440)
fixed=json.load(open('examples/lantern.json')); fixed['machine']['gap_mm']=6;fixed['machine']['tick_mm']=2
for i in range(24):
 ticks=sorted(rng.randrange(1,13) for _ in range(4)); windows=[rng.randint(0,4) for t in ticks];expected=[]
 for cap in range(max(windows)+1):
  all_positions=[[None,*range(max(0,t-min(w,cap)), t+min(w,cap)+1)] for t,w in zip(ticks,windows)]
  scores=[]
  for arr in itertools.product(*all_positions):
   yes=[v for v in arr if v is not None]
   if all(b-a>=3 for a,b in zip(yes,yes[1:])):scores.append((-len(yes),sum((t-v)**2 for t,v in zip(ticks,arr) if v is not None)))
  retained,err=min(scores); entry=dict(cap=cap,holes=-retained,sse=err)
  if not expected or [entry[k] for k in ('holes','sse')]!=[expected[-1][k] for k in ('holes','sse')]:expected.append(entry)
 fixed['notes']=[dict(id=str(k),tick=t,pitch='C4',window=w) for k,(t,w) in enumerate(zip(ticks,windows))]; p=work/'score.json';p.write_text(json.dumps(fixed))
 got=json.loads(subprocess.check_output([sys.executable,'-B','stripwright.py','frontier',p]))
 assert got==expected
print('24 scores; every retained frontier matches exhaustive cap-by-cap search')
