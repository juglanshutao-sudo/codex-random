from pathlib import Path
from itertools import permutations,combinations
from collections import defaultdict
import csv,json,subprocess,sys,tempfile
p=Path(sys.argv[1]).resolve()
def cli(*args):
 return json.loads(subprocess.check_output([sys.executable,'-B',p/'issue_clock.py','query',*args,'--json']))
def check(graph,lat,resources,scratch):
 n=len(graph); deps=[v['args'] for v in graph]
 # Enumerate slot assignments including idle cycles, instead of computing earliest
 # issue for a fixed order. Every earliest feasible order fits the horizon below.
 gaps=[max([1]+[r['gap'] for r in resources.values() if v['op'] in r['ops']]+[lat[v['op']]]) for v in graph]
 T=sum(gaps)
 best={k:None for k in range(n+1)}; schedules=0
 for order in permutations(range(n)):
  rank={v:i for i,v in enumerate(order)}
  if any(rank[a]>=rank[b] for b in order for a in deps[b]): continue
  pressure=max(sum(rank[a]<=cut and any(a in deps[v] and rank[v]>cut for v in order) for a in order) for cut in range(n))
  for when in combinations(range(T),n):
   t=dict(zip(order,when))
   if any(t[a]+lat[graph[a]['op']]>t[b] for b in order for a in deps[b]):continue
   feasible=True
   for r in resources.values():
    vals=[t[v] for v in order if graph[v]['op'] in r['ops']]
    if any(b-a<r['gap'] for a,b in zip(vals,vals[1:])):feasible=False;break
   if not feasible:continue
   makespan=max(t[v]+lat[graph[v]['op']] for v in order)
   schedules+=1
   for k in range(pressure,n+1):
    if best[k] is None or (makespan,pressure)<best[k]:best[k]=(makespan,pressure)
 scratch.joinpath('g.json').write_text(json.dumps({'nodes':graph}))
 scratch.joinpath('r.json').write_text(json.dumps(resources))
 for k,expected in best.items():
  cert=cli(scratch/'g.json','--cap',str(k),'--resources',scratch/'r.json','--latencies',json.dumps(lat))
  assert ((cert['schedule']['makespan'],cert['schedule']['peak']) if cert['schedule'] else None)==expected,(k,cert,expected)
 return schedules
lat={'const':2,'add':1,'mul':3,'xor':2}
g=[{'op':'const','args':[],'value':3},{'op':'const','args':[],'value':1},{'op':'mul','args':[0,0]},{'op':'add','args':[0,1]},{'op':'xor','args':[2,3]}]
with tempfile.TemporaryDirectory() as tmp:
 full=0
 for rs in [{},{'a':{'ops':['const','mul'],'gap':3}},{'a':{'ops':['const','xor'],'gap':2},'b':{'ops':['add','mul','xor'],'gap':3}}]:
  full+=check(g,lat,rs,Path(tmp))
print('18 cap/resource optima or infeasibility results matched all',full,'enumerated admissible issue-time schedules including idle slots')
rows=list(csv.DictReader((p/'evidence/penalties.csv').open()))
assert sum(int(r['necessary_cycles']) for r in rows)==9
assert sum(int(r['pressure_heuristic_regret']) for r in rows)==2
print('paired penalties: 9 necessary cycles and 2 avoidable')
