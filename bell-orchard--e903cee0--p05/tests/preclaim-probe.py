from collections import deque
from itertools import product
from time import perf_counter
for n in (3,4,5,6):
    start=perf_counter()
    edges=[[j for j in range(n) if abs(i-j)<=1] for i in range(n)]
    zero=(0,)*n
    def press(board,i):
        return tuple((x+(j in edges[i]))%3 for j,x in enumerate(board))
    distances={zero:0}
    queue=deque([zero])
    while queue:
        board=queue.popleft()
        for i in range(n):
            nxt=press(board,i)
            if nxt not in distances:
                distances[nxt]=distances[board]+1
                queue.append(nxt)
    counts={}
    for vector in product(range(3),repeat=n):
        board=zero
        for i,m in enumerate(vector):
            for _ in range(m): board=press(board,i)
        counts[board]=min(sum(vector),counts.get(board,1000))
    assert counts==distances
    print(n,len(counts),max(counts.values()),f'{(perf_counter()-start)*1000:.1f}ms')
