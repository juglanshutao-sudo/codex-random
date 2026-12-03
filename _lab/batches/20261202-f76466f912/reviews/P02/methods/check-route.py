"""Rebuild the route adjacency graph from complete paths. Check every source/target pair."""
import sys,json,itertools
from pathlib import Path
from collections import deque
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from lab import checked
from routes import connect,verify_route
for name in ('cube','chain-product','diamond'):
    path=root/'examples'/f'{name}.json'
    if not path.exists():continue
    graph=checked(json.loads(path.read_text()))
    paths=[]
    def search(s,t):
        if s==graph['end']:paths.append(tuple(t));return
        for e in graph['edges']:
            if e['source']==s:search(e['target'],[*t,e['rotation']])
    search(graph['start'],[])
    adj={p:[q for q in paths if any(q==p[:i]+(p[i+1],p[i])+p[i+2:] for i in range(len(p)-1))] for p in paths}
    total=0;maximum=0
    for start in paths:
        distance={start:0};q=deque([start])
        while q:
            here=q.popleft()
            for there in adj[here]:
                if there not in distance:distance[there]=distance[here]+1;q.append(there)
        for end in paths:
            cert=connect(graph,list(start),list(end))
            independently=distance[end]
            assert len(cert['steps'])==independently and verify_route(graph,cert)['shortest']
            total+=1;maximum=max(maximum,independently)
    print(name,len(paths),total,maximum)
