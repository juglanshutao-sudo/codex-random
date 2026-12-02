"""Independent small FIFO graph oracle: explicit cell sets, no production imports.

This is intentionally simple and slow. It checks rays by translating actual
occupied cells at each integer distance, not by forbidden-difference tables.
"""
from collections import deque
from itertools import combinations

DIRECTIONS=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))


def enumerate_graph(recipe, *, first_only=False, radius=6, depth_limit=40,
                    max_group=None, node_limit=10000):
    pieces=sorted(recipe['pieces'],key=lambda p:p['id']);names=[p['id'] for p in pieces]
    cells=[set(tuple(c) for c in p['cells']) for p in pieces];n=len(pieces)
    group_limit=n-1 if max_group is None else max_group
    start=((1<<n)-1,tuple((0,0,0) for _ in pieces));nodes=[start];parents=[None];depths=[0]
    queue=deque([0]);index={start:0};expanded=[];queries=0;admissions=0;found=None
    def frame(mask,offsets):
        origin=next((offsets[i] for i in range(n) if mask&(1<<i)),(0,0,0))
        return mask,tuple(tuple(offsets[i][a]-origin[a] for a in range(3)) if mask&(1<<i) else (0,0,0) for i in range(n))
    def occupants(state):return {i:{tuple(c[a]+state[1][i][a] for a in range(3)) for c in cells[i]} for i in range(n) if state[0]&(1<<i)}
    def translation_free(occupied,moving,delta):
        fixed=set().union(*(v for i,v in occupied.items() if i not in moving))
        moved={tuple(c[a]+delta[a] for a in range(3)) for i in moving for c in occupied[i]}
        return not fixed.intersection(moved)
    def ray_distance(occupied,pid,d):
        other=set().union(*(v for i,v in occupied.items() if i!=pid))
        if not other:return 2
        a=next(k for k in range(3) if d[k]);values=[c[a] for c in occupied[pid]];stationary=[c[a] for c in other]
        travel=max(1,max(stationary)+2-min(values) if d[a]>0 else max(values)+2-min(stationary))
        for step in range(1,travel+1):
            shifted={tuple(c[k]+step*d[k] for k in range(3)) for c in occupied[pid]}
            if shifted&other:return None
        return travel
    def isolated(occupied):
        ids=list(occupied)
        if len(ids)<3:return None
        allowed=[]
        for size in range(1,len(ids)):
            for group in combinations(ids,size):
                for d in DIRECTIONS:
                    if translation_free(occupied,group,d):allowed.append(set(group))
        keys=[]
        for pid in ids:
            if any(ray_distance(occupied,pid,d) is not None for d in DIRECTIONS) and allowed and all(g=={pid} or g==set(ids)-{pid} for g in allowed):keys.append(pid)
        return keys[0] if len(keys)==1 else None
    while queue and len(expanded)<node_limit:
        current=queue.popleft();expanded.append(current);state=nodes[current];depth=depths[current]
        if depth>=depth_limit:continue
        occupied=occupants(state);ids=list(occupied);stage=n-len(ids);goals=recipe.get('goals',{});order=goals.get('removal_order',[])
        name=order[stage] if stage<len(order) else goals.get('first_key') if stage==0 else None
        wanted=names.index(name) if name is not None else None;strict=stage<goals.get('recursive_depth',0)
        if strict:
            key=isolated(occupied)
            if key is None or wanted is not None and wanted!=key:continue
            wanted=key
        candidates=[]
        for pid in ids:
            if wanted is None or pid==wanted:
                candidates.extend(('remove',(pid,),d) for d in DIRECTIONS)
        if not strict:
            for size in range(1,min(group_limit,len(ids)-1)+1):
                for group in combinations(ids,size):candidates.extend(('prepare',group,d) for d in DIRECTIONS)
        for kind,group,d in candidates:
            queries+=1;axis=next(k for k in range(3) if d[k])
            if kind=='remove':
                amount=ray_distance(occupied,group[0],d)
                if amount is None:continue
                nxt=frame(state[0]&~(1<<group[0]),state[1])
            else:
                if not translation_free(occupied,group,d):continue
                offsets=[tuple(state[1][i][a]+(d[a] if i in group else 0) for a in range(3)) for i in range(n)]
                nxt=frame(state[0],offsets);amount=1
                if any(abs(v)>radius for i,off in enumerate(nxt[1]) if nxt[0]&(1<<i) for v in off):continue
            if nxt in index:continue
            move={'kind':kind,'pieces':[names[i] for i in group],'axis':'xyz'[axis],'distance':amount*d[axis]}
            new=len(nodes);index[nxt]=new;nodes.append(nxt);parents.append((current,move));depths.append(depth+1);admissions+=1
            if not nxt[0] or first_only and kind=='remove':found=new;break
            queue.append(new)
        if found is not None:break
    path=[];cursor=found
    while cursor is not None and parents[cursor] is not None:
        cursor,move=parents[cursor];path.append(move)
    return {'status':'solved' if found is not None else 'unknown','states':nodes,
            'parents':parents,'depths':depths,'expanded_order':expanded,
            'moves':list(reversed(path)),'candidate_queries':queries,
            'admissions':admissions,'work_units':len(expanded)+queries+admissions,
            'frontier':list(queue),'found':found}
