"""Gray-code transition through all undirected 3x2 subgraphs; Floyd–Warshall independently."""
import json,subprocess,sys
from pathlib import Path
from math import inf
from itertools import product
work=Path(sys.argv[1]); nodes=range(6); edges=[(0,1),(1,2),(3,4),(4,5),(0,3),(1,4),(2,5)]
events=[]; masks=[j^(j>>1) for j in range(128)]
for a,b in zip(masks,masks[1:]):
 k=(a^b).bit_length()-1
 events.append({'name':str(b),'set':[[*edges[k],1+k%4 if b&(1<<k) else None]]})
counts=[0,0]
for start,goal in [(0,5),(5,0),(1,1),(3,2)]:
 spec=dict(width=3,height=2,start=start,goal=goal,edges=[],events=events)
 name=work/f'gray-{start}-{goal}.json';name.write_text(json.dumps(spec))
 out=subprocess.check_output([sys.executable,'-B','study.py','replay',str(name)],text=True)
 for mask,line in zip(masks,out.splitlines(),strict=True):
  result=json.loads(line);d=[[0 if i==j else inf for j in nodes] for i in nodes]
  initial={}
  for k,(u,v) in enumerate(edges):
   if mask&(1<<k):d[u][v]=d[v][u]=1+k%4;initial[u,v]=initial[v,u]=1+k%4
  for k,i,j in product(nodes,repeat=3):d[i][j]=min(d[i][j],d[i][k]+d[k][j])
  val=d[start][goal];p=result['path']
  if val==inf:assert result['cost']==None and p==[];counts[0]+=1
  else:assert result['cost']==val==sum(initial[a,b] for a,b in zip(p,p[1:])) and p[0]==start and p[-1]==goal;counts[1]+=1
print('Floyd–Warshall / witness cases: unreachable, reachable',counts)
