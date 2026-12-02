import sys
from pathlib import Path
from collections import Counter
import json
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path
root=Path(sys.argv[1]).resolve()
js=json.loads((root/'rooms.json').read_text())
for item in js:
 coords=[(r,c) for r,line in enumerate(item['map']) for c,ch in enumerate(line) if ch!='#']
 nbr={i:[coords.index(v) for v in ((r-1,c),(r,c+1),(r+1,c),(r,c-1)) if v in coords] for i,(r,c) in enumerate(coords)}
 edges=[(i,j) for i,others in nbr.items() for j in others]
 rows,cols=zip(*edges); matrix=csr_matrix(([1.]*len(edges),(rows,cols)),shape=(len(coords),len(coords)))
 de=shortest_path(matrix,directed=False,unweighted=True)
 bells={int(row[c]):coords.index((r,c)) for r,row in enumerate(item['map']) for c in range(len(row)) if row[c].isdigit()}
 target=tuple(coords.index(tuple(p)) for p in item['goals']); start=tuple(coords.index(tuple(p)) for p in item['start'])
 frontier=Counter({(*start,item['strikes'],0):1})
 for step in range(1,item['beats']+1):
  after=Counter(); solutions=0
  for (m,n,budget,echo),count in frontier.items():
   for act in [0]+(list(bells) if budget else []):
    src=act or echo; cap=(item['range'][src-1]-(act==0)) if src else -1
    def move(i,sign):
     if not src: return i
     f=de[bells[src]]
     if f[i]>cap:return i
     return min((i,*nbr[i]),key=lambda j:sign*f[j])
    mm,nn=move(m,1),move(n,-1)
    if mm==nn or (mm,nn)==(n,m): mm,nn=m,n
    remaining=budget-(act!=0)
    if (mm,nn)==target: solutions+=count
    elif remaining or act: after[mm,nn,remaining,act]+=count
  if solutions:
   print(item['id'],step,solutions);break
  frontier=after
