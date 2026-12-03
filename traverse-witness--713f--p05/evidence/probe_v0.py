"""判据：删一条之后，余网能否从任意根传播出一致的坐标？"""
from collections import defaultdict, deque

# 两条三角形共享 AB，AB 本应向东 8 m，记录成向西 8 m。
legs = [('A','B',(-8,0,0)), ('B','C',(0,6,0)), ('C','A',(-8,-6,0)),
        ('A','D',(0,-6,0)), ('D','B',(8,6,0))]


def consistent(edges):
    adj = defaultdict(list)
    for a,b,v in edges:
        adj[a].append((b,v))
        adj[b].append((a,tuple(-x for x in v)))
    coords = {}
    for root in adj:
        if root in coords:
            continue
        coords[root] = (0,0,0)
        queue = deque([root])
        while queue:
            a = queue.popleft()
            for b,v in adj[a]:
                p = tuple(x+y for x,y in zip(coords[a],v))
                if b in coords and coords[b] != p:
                    return False
                if b not in coords:
                    coords[b] = p
                    queue.append(b)
    return True


for count, expected in [(3, [0,1,2]), (5, [0])]:
    subset = legs[:count]
    assert not consistent(subset)
    candidates = [i for i in range(count) if consistent(subset[:i]+subset[i+1:])]
    print(f'{count} legs / consistent after deletion: {[subset[i][:2] for i in candidates]}')
    assert candidates == expected
