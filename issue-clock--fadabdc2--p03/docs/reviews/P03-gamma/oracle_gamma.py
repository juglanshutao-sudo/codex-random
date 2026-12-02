import json,csv,hashlib
from collections import Counter,defaultdict
from itertools import permutations
graphrows=[json.loads(l) for l in open('evidence/graphs.jsonl')]
refs={(g['id'],g['model']):g for g in (json.loads(l) for l in open('evidence/frontiers.jsonl'))}
perms=list(permutations(range(8)));positions=[tuple(P.index(i) for i in range(8)) for P in perms]
checks=n_orders=0
for g in graphrows:
 nodes=g["nodes"]
 assert hashlib.sha256(json.dumps(nodes,sort_keys=True,separators=(',',':')).encode()).hexdigest()==g['sha256']
 if len(nodes)!=8:continue
 deps=[(a,i) for i,node in enumerate(nodes) for a in set(node['args'])]
 orders=[(P,pos) for P,pos in zip(perms,positions) if all(pos[a]<pos[i] for a,i in deps)]
 for model in ('mixed','unit'):
  scores=set()
  for order,pos in orders:
   finish={};next_t=0
   for i in order:
    t=max((next_t,*(finish[p] for p in nodes[i]['args'])))
    finish[i]=t+(4 if model=='mixed' and nodes[i]['op']=='mul' else 1);next_t=t+1
   live=max(len({a for a,i in deps if pos[a]<=j<pos[i]}) for j in range(8))
   scores.add((max(finish.values()),live))
  frontier={(t,p) for t,p in scores if not any((s,q)!=(t,p) and s<=t and q<=p for s,q in scores)}
  target=refs[g['id'],model]
  assert frontier=={(r['makespan'],r['peak']) for r in target['frontier']} and len(orders)==target['orders']
  checks+=1; n_orders+=len(orders)
ms=defaultdict(dict)
for row in csv.DictReader(open('evidence/measurements.csv')):
 if '.8.' in row['graph'] and row['model']=='mixed' and row['budget']=='2':
  ms[row['graph']][row['policy']]=tuple(map(int,(row['makespan'],row['peak'])))
groups=Counter();hits=[]
for g,v in ms.items():
 d=[(b>a)-(b<a) for b,a in zip(v['pressure'],v['critical'])];groups[tuple(d)]+=1
 if d==[1,-1]: hits.append(g)
print('verified graph digests',len(graphrows),'permutation frontiers',checks,'orders',n_orders,'qualifying',hits,'signs',groups)
