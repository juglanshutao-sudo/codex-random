import sys
from collections import deque
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from frechet import exact, greedy, decide, certificate

def distance(a,b,i,j):
    return sum((x-y)**2 for x,y in zip(a[i],b[j]))

a,b = [[(x,0) for x in seq] for seq in ([0,3,5,0],[0,4,1,7,0])]
def bfs(t):
    todo = deque([(0,0)])
    seen = set()
    while todo:
        i,j = todo.popleft()
        if (i,j) in seen or distance(a,b,i,j)>t:
            continue
        seen.add((i,j))
        if (i+1,j+1)==(len(a),len(b)):
            return True
        todo.extend((u,v) for u,v in ((i+1,j),(i,j+1),(i+1,j+1)) if u<len(a) and v<len(b))
    return False

oracle = next(t for t in sorted({distance(a,b,i,j) for i in range(len(a)) for j in range(len(b))}) if bfs(t))
path = greedy(a,b)
print("BFS threshold",oracle, "exact",exact(a,b),"witness",certificate(a,b,oracle),"greedy",path)
print("greedy peak",max(distance(a,b,i,j) for i,j in path))
for i,j in path[:-1]:
    options = [distance(a,b,u,v) for u,v in ((i+1,j+1),(i+1,j),(i,j+1)) if u<len(a) and v<len(b)]
    print("greedy point",i,j,"candidate distances",options,"min multiplicity",options.count(min(options)))
for peak_at in (1,25,50,98):
    n=100
    shock=[(0,0)]*n
    shock[peak_at]=(0,2)
    flat=[(0,0)]*n
    print("row/column swap index",peak_at, "same endpoints; exact and decisions",
          exact(shock,flat),exact(flat,shock),decide(shock,flat,0),decide(flat,shock,0))
