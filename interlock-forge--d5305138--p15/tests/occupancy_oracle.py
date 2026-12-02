"""Small independent first-release oracle using explicit occupied-cell sets.

No solver classes, difference tables, collision helpers or canonicalizer imports.
This deliberately slow implementation is only a bounded test oracle.
"""
from collections import deque
from itertools import combinations

def first_release(recipe,key,max_group=None,depth_limit=4):
    ids=sorted(p['id'] for p in recipe['pieces']);cells={p['id']:{tuple(c) for c in p['cells']} for p in recipe['pieces']};n=len(ids);key_index=ids.index(key)
    directions=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)];limit=n-1 if max_group is None else max_group
    start=((0,0,0),)*n;queue=deque([(start,0)]);seen={start};clipped=False
    def occupy(state):return [{tuple(c[k]+state[i][k] for k in range(3)) for c in cells[pid]} for i,pid in enumerate(ids)]
    def has_ray(sets):
        moving=sets[key_index];fixed=set().union(*(sets[i] for i in range(n) if i!=key_index))
        for d in directions:
            axis=next(k for k in range(3) if d[k]);sign=d[axis]
            for t in range(1,300):
                shifted={tuple(c[k]+t*d[k] for k in range(3)) for c in moving}
                if shifted&fixed:break
                if (min(c[axis] for c in shifted)>=max(c[axis] for c in fixed)+1 if sign>0 else max(c[axis] for c in shifted)+1<=min(c[axis] for c in fixed)):return True
        return False
    while queue:
        state,depth=queue.popleft();sets=occupy(state)
        if has_ray(sets):return {'level':depth+1,'states':len(seen),'exhausted':False,'method':'explicit occupied sets; all proper groups; bounded preparatory BFS'}
        if depth>=depth_limit:clipped=True;continue
        for size in range(1,min(limit,n-1)+1):
            for moving in combinations(range(n),size):
                fixed=set().union(*(sets[i] for i in range(n) if i not in moving))
                for d in directions:
                    swept_endpoint=set().union(*({tuple(c[k]+d[k] for k in range(3)) for c in sets[i]} for i in moving))
                    if swept_endpoint&fixed:continue
                    ns=[tuple(state[i][k]+(d[k] if i in moving else 0) for k in range(3)) for i in range(n)];origin=ns[0]
                    nxt=tuple(tuple(o[k]-origin[k] for k in range(3)) for o in ns)
                    if nxt not in seen:seen.add(nxt);queue.append((nxt,depth+1))
    return {'level':None,'states':len(seen),'exhausted':not clipped,'method':'explicit occupied sets; all proper groups; bounded preparatory BFS'}
