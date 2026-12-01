"""Independent V0 feasibility sample, outside the registered setting."""
from collections import deque
import json

def distances(start):
    queue = deque([start])
    dist = {start: 0}
    while queue:
        x, y = u = queue.popleft()
        for v in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            a,b = v
            if 0 <= a <= 20 and 0 <= b <= 20 and not (a==10 and b<20) and v not in dist:
                dist[v] = dist[u]+1
                queue.append(v)
    return dist

s,t = (6,4),(14,4)
landmark = distances((0,0))
print(json.dumps(dict(exact=distances(s)[t], manhattan=8,
                      corner_bound=abs(landmark[s]-landmark[t])), indent=2))
