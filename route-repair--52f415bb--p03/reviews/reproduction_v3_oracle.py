import csv,sys,json,statistics
from pathlib import Path
from scipy.sparse.csgraph import shortest_path
from scipy.sparse import lil_matrix
sys.path.insert(0,str(Path.cwd()))
from stress import stress_trace
from study import replay
run=Path(sys.argv[1])
for filename in ['stress-steps.csv','stress-summary.csv']:
 r=list(csv.DictReader((run/filename).open()));old=list(csv.DictReader((Path('evidence/v3')/filename).open()))
 assert len(r)==len(old) and all(all(a[k]==b[k] for k in a if not k.endswith('_ns')) for a,b in zip(r,old))
 print(filename,len(r),'all non-timing fields match')
for mode in ['route','uniform']:
 r=[a for a in old if a['mode']==mode];print(mode,'median',statistics.median(float(a['ratio']) for a in r),'unreachable',sum(int(a['disconnected']) for a in r))
for mode in ['route','uniform']:
 t=stress_trace(51901,70,mode);m=lil_matrix((t['width']*t['height'],)*2)
 for a,b,v in t['edges']:m[a,b]=m[b,a]=v
 for j,(r,p) in enumerate(replay(t)):
  if j:
   for a,b,w in t['events'][j-1]['set']:m[a,b]=m[b,a]=w or 0
  truth=shortest_path(m.tocsr(),indices=t['start'])[t['goal']]
  assert (r['cost'] if r['cost'] is not None else float('inf'))==truth
 print('new seed=51901',mode,'independent SciPy csgraph states',j+1)
t=dict(width=3,height=1,start=0,goal=2,edges=[[0,1,4],[1,2,2]],events=[dict(name='mixed',set=[[1,0,4],[1,2,7]]),dict(name='undo',set=[[2,1,7]])])
a=[(r['requested_edits'],r['edits'],r['touched_prior_path']) for r,p in replay(t)]
print('requested,effective,prior-path',a);assert a==[(0,0,0),(2,1,1),(1,0,0)]
