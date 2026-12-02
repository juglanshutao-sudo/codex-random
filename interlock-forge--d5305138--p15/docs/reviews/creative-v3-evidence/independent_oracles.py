"""Reviewer's own occupancy BFS, continuous time-interval sweep and STL readback.
No imports from production search, collision, validator or mesh code.
"""
from collections import defaultdict,deque
from itertools import combinations,product
from pathlib import Path
import math,struct

D=((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))

def overlap_during(p,q,delta):
    lo,hi=0.,1.
    for x,y,v in zip(p,q,delta):
        if v==0:
            if abs(x-y)>=1:return False
        else:
            a,b=(y-x-1)/v,(y-x+1)/v
            lo=max(lo,min(a,b));hi=min(hi,max(a,b))
    return lo<hi

def sweep_trace(recipe,trace):
    cells={p['id']:p['cells'] for p in recipe['pieces']};active=set(cells);offset={p:[0,0,0] for p in cells};count=0;actions=0
    def traverse(move,reverse=False):
        nonlocal count,actions
        group=set(move['pieces']);axis='xyz'.index(move['axis']);delta=[0,0,0];delta[axis]=move['distance']*(-1 if reverse else 1)
        for i in group:
            for j in active-group:
                for a in cells[i]:
                    p=[a[k]+offset[i][k] for k in range(3)]
                    for b in cells[j]:
                        q=[b[k]+offset[j][k] for k in range(3)];count+=1
                        if overlap_during(p,q,delta):raise AssertionError(('continuous collision',i,j,p,q,delta))
        for i in group:offset[i][axis]+=delta[axis]
        actions+=1
    for move in trace['moves']:
        assert set(move['pieces'])<=active
        traverse(move)
        if move['kind']=='remove':
            assert len(move['pieces'])==1
            piece=move['pieces'][0];axis='xyz'.index(move['axis']);others=active-{piece}
            if others:
                a=[c[axis]+offset[piece][axis] for c in cells[piece]];b=[c[axis]+offset[p][axis] for p in others for c in cells[p]]
                assert min(a)>=max(b)+1 if move['distance']>0 else max(a)+1<=min(b)
            active.remove(piece)
    assert not active
    for move in reversed(trace['moves']):
        if move['kind']=='remove':active.add(move['pieces'][0])
        traverse(move,True)
    assert active==set(cells) and all(p==[0,0,0] for p in offset.values())
    return {'full_motion_intervals_including_reverse':actions,'voxel_pair_intervals_checked':count,'returned_exactly':True,'method':'strict intersection of open collision-time intervals over each entire move, forward and reverse; independent of unit-substep production validator'}

def graph(recipe,first=False,radius=6,depth_limit=40,max_group=None):
    pieces=sorted(recipe['pieces'],key=lambda x:x['id']);names=[x['id'] for x in pieces];cells=[set(map(tuple,x['cells'])) for x in pieces];n=len(cells);max_group=n-1 if max_group is None else max_group
    def canonical(mask,offset):
        live=[i for i in range(n) if mask>>i&1]
        origin=offset[live[0]] if live else (0,0,0)
        return mask,tuple(tuple(offset[i][k]-origin[k] for k in range(3)) if i in live else (0,0,0) for i in range(n))
    def sets(state):return {i:{tuple(c[k]+state[1][i][k] for k in range(3)) for c in cells[i]} for i in range(n) if state[0]>>i&1}
    def can_shift(world,group,d):
        stationary=set().union(*(x for i,x in world.items() if i not in group))
        return not any(tuple(p[k]+d[k] for k in range(3)) in stationary for i in group for p in world[i])
    def remove_distance(world,i,d):
        others=set().union(*(x for j,x in world.items() if j!=i));axis=next(k for k in range(3) if d[k]);sign=d[axis]
        if not others:return 2
        for p in world[i]:
            for q in others:
                if all(p[k]==q[k] for k in range(3) if k!=axis) and (q[axis]-p[axis])*sign>0:return None
        return max(1,max(q[axis] for q in others)-min(p[axis] for p in world[i])+2 if sign>0 else max(p[axis] for p in world[i])-min(q[axis] for q in others)+2)
    start=canonical((1<<n)-1,[(0,0,0)]*n);states=[start];parent=[-1];actions=[None];depth=[0];seen={start:0};queue=deque([0]);expanded=[];queries=0;goal=None
    while queue and goal is None:
        node=queue.popleft();expanded.append(node);state=states[node];world=sets(state);live=sorted(world);stage=n-len(live)
        if depth[node]>=depth_limit:continue
        order=recipe['goals'].get('removal_order',[]);wanted=order[stage] if stage<len(order) else recipe['goals'].get('first_key') if stage==0 else None
        strict=stage<recipe['goals'].get('recursive_depth',0)
        if strict:
            mobile=[set(g) for size in range(1,len(live)) for g in combinations(live,size) for d in D if can_shift(world,set(g),d)]
            keys=[i for i in live if len(live)>=3 and any(remove_distance(world,i,d) is not None for d in D) and mobile and all(g=={i} or g==set(live)-{i} for g in mobile)]
            if len(keys)!=1 or wanted is not None and wanted!=names[keys[0]]:continue
            wanted=names[keys[0]]
        candidates=[(0,(i,),j) for i in live if wanted is None or names[i]==wanted for j in range(6)]
        if not strict:candidates.extend((1,g,j) for size in range(1,min(max_group,len(live)-1)+1) for g in combinations(live,size) for j in range(6))
        for kind,group,di in candidates:
            queries+=1;d=D[di];offset=list(state[1]);mask=state[0];distance=1
            if kind==0:
                distance=remove_distance(world,group[0],d)
                if distance is None:continue
                mask &= ~(1<<group[0])
            else:
                if not can_shift(world,set(group),d):continue
                for i in group:offset[i]=tuple(offset[i][k]+d[k] for k in range(3))
            nxt=canonical(mask,offset)
            if kind and any(abs(x)>radius for i,p in enumerate(nxt[1]) if mask>>i&1 for x in p):continue
            if nxt in seen:continue
            ni=len(states);states.append(nxt);parent.append(node);depth.append(depth[node]+1);actions.append([kind,sum(1<<i for i in group),di,distance]);seen[nxt]=ni
            if mask==0 or first and mask.bit_count()<n:goal=ni;break
            queue.append(ni)
    rows=[[s[0],[x for p in s[1] for x in p],parent[i],actions[i],depth[i]] for i,s in enumerate(states)]
    return {'status':'solved' if goal is not None else 'exhausted','nodes':rows,'queue':list(queue),'expanded_ids':expanded,'candidate_queries':queries,'admissions':len(states)-1,'units':len(expanded)+queries+len(states)-1,'found':goal,'level':depth[goal] if goal is not None else None}

def stl_read(path):
    b=Path(path).read_bytes();n=struct.unpack_from('<I',b,80)[0];assert len(b)==84+50*n
    verts=[];tri=[];index={}
    for i in range(n):
        v=struct.unpack_from('<12fH',b,84+50*i)[3:12];ids=[]
        for k in range(0,9,3):
            p=tuple(v[k:k+3]);assert all(math.isfinite(x) for x in p)
            if p not in index:index[p]=len(verts);verts.append(p)
            ids.append(index[p])
        assert len(set(ids))==3;tri.append(ids)
    edges=defaultdict(list);links=defaultdict(list);adj=[set() for _ in tri];volume=0.
    for ti,t in enumerate(tri):
        a,b,c=(verts[i] for i in t);volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
        for j in range(3):
            u,v=t[j],t[(j+1)%3];edges[tuple(sorted((u,v)))].append((u,v,ti));links[t[j]].append((t[(j+1)%3],t[(j+2)%3]))
    for uses in edges.values():
        assert len(uses)==2 and uses[0][:2]==uses[1][1::-1]
        a,b=uses[0][2],uses[1][2];adj[a].add(b);adj[b].add(a)
    seen={0};todo=[0]
    while todo:
        for j in adj[todo.pop()]-seen:seen.add(j);todo.append(j)
    assert len(seen)==len(tri) and volume>0
    for v,pairs in links.items():
        link=defaultdict(set)
        for a,b in pairs:link[a].add(b);link[b].add(a)
        assert all(len(x)==2 for x in link.values());seen={next(iter(link))};todo=list(seen)
        while todo:
            for j in link[todo.pop()]-seen:seen.add(j);todo.append(j)
        assert len(seen)==len(link)
    return {'vertices':len(verts),'triangles':len(tri),'edges':len(edges),'closed_oriented_single_surface':True,'all_vertex_links_single_cycle':True,'volume_mm3':volume,'bounds_mm':[[min(p[k] for p in verts) for k in range(3)],[max(p[k] for p in verts) for k in range(3)]]}

def erosion_volume(cells,pitch,inset):
    """Independent arrangement integration: each box survives iff its inset cube is
    contained in the original union. No production mesh generation is used."""
    owned=set(map(tuple,cells));axes=[]
    for k in range(3):
        lo=min(p[k] for p in owned);hi=max(p[k] for p in owned)+1
        edges=sorted({lo*pitch+inset,hi*pitch-inset,*[b*pitch+s*inset for b in range(lo,hi+1) for s in (-1,1) if lo*pitch+inset<=b*pitch+s*inset<=hi*pitch-inset]})
        axes.append([(a,b,(a+b)/2) for a,b in zip(edges,edges[1:]) if b>a])
    total=0.
    for intervals in product(*axes):
        touched=[range(math.floor((m-inset+1e-9)/pitch),math.floor((m+inset-1e-9)/pitch)+1) for _,_,m in intervals]
        if all(p in owned for p in product(*touched)):total+=math.prod(b-a for a,b,m in intervals)
    return total
