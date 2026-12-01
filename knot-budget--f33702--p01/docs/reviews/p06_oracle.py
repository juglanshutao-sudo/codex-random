"""Independent oracle on published raw samples and on new, seeded rational data."""
import csv
from collections import defaultdict, deque, Counter
from fractions import Fraction as F
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys

base=Path(sys.argv[1])
def cord(x,y,i,j):
 a,b=x[i],x[j]
 return max((abs((b-a)*y[t] - (b-x[t])*y[i]-(x[t]-a)*y[j])/(b-a)
             for t in range(i,j+1)), default=F(0))
def geometry(x,y):
 return {(i,j):cord(x,y,i,j) for i in range(len(x)) for j in range(i+1,len(x))}
def minimal(cost,n,e):
 queue=deque([(0,0)])
 seen={0}
 while queue:
  pos,steps=queue.popleft()
  if pos==n-1: return steps
  for end in range(pos+1,n):
   if end not in seen and cost[pos,end]<=e:
    seen.add(end);queue.append((end,steps+1))
def naive(cost,n,e):
 pos=0
 segments=0
 while pos<n-1:
  end=pos+1
  while end+1<n and cost[pos,end+1] <= e: end+=1
  pos=end;segments+=1
 return segments

curves=defaultdict(list)
for row in csv.DictReader((base/'evidence/study/samples.csv').open()):
 curves[row['family'],row['seed']].append((F(row['time']),F(row['value'])))
by= {}
for key,samples in curves.items():
 x,y=zip(*samples)
 by[key]=geometry(x,y),geometry(list(map(F,range(len(y)))),y),len(y)
summary=Counter()
for record in csv.DictReader((base/'evidence/study/conditions.csv').open()):
 c,uniform,n=by[record['family'],record['seed']]
 e=F(record['epsilon'])
 for kind,cost,optimal in [('optimal',c,True),('regular',uniform,True),('greedy',c,False)]:
  z=tuple(map(int,record[kind+'_knots'].split()))
  seg= (minimal if optimal else naive)(cost,n,e)
  err=max(cost[i,j] for i,j in zip(z,z[1:]))
  assert z[0]==0 and z[-1]==n-1 and all(a<b for a,b in zip(z,z[1:]))
  assert len(z)-1==seg==int(record[kind+'_segments'])
  assert err==F(record[kind+'_error'])<=e
  summary['verified_paths']+=1
 a,b,r=(int(record[k+'_segments']) for k in ('greedy','optimal','regular'))
 summary['violations_threshold']+=a*10>b*11
 summary['regular_minus_optimal_'+str((r>b)-(r<b))]+=1

rng=random.Random(549)
for s in range(15):
 n=rng.randrange(4,10)
 x=[F(10**18,13)]
 for i in range(n-1): x.append(x[-1]+F(rng.randrange(1,9),rng.randrange(2,12)))
 y=[F(rng.randrange(-9,10),rng.randrange(1,9)) for _ in x]
 csv_input='time,value\n'+''.join(f'{a},{b}\n' for a,b in zip(x,y))
 proc=subprocess.run([sys.executable,'-B',base/'knot.py','frontier','-','--max-knots',str(n)],input=csv_input,text=True,capture_output=True,check=True)
 data=json.loads(proc.stdout)
 cost=geometry(x,y)
 for item in data['curve']:
  k=item['budget']
  candidates=(z for size in range(k-1) for z in itertools.combinations(range(1,n-1),size))
  loss=lambda z:max(cost[a,b] for a,b in zip((0,)+z,z+(n-1,)))
  best=min((loss(z),len(z)+2) for z in candidates)
  z=tuple(p['index'] for p in item['knots'])
  assert (loss(z[1:-1]),len(z))==best and F(item['max_error'])==best[0]
  summary['rational_budget_cases']+=1
print(dict(summary))
