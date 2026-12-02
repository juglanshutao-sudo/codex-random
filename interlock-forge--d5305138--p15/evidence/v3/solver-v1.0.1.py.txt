"""Bounded axial configuration BFS; bounded misses are always unknown."""
from collections import deque
from itertools import combinations
import math
import time
from .model import DIRS,validate_recipe

class Space:
    def __init__(self,recipe):
        self.r=validate_recipe(recipe);self.ids=[p['id'] for p in self.r['pieces']]
        self.cells=[tuple(map(tuple,p['cells'])) for p in self.r['pieces']];self.n=len(self.ids)
        if sum(map(len,self.cells))>256:raise ValueError('solver supports at most 256 voxels; edit/export support larger recipes')
        self.forbidden={(i,j):{tuple(a[k]-b[k] for k in range(3)) for a in self.cells[i] for b in self.cells[j]} for i in range(self.n) for j in range(self.n) if i!=j}
        self.start=((1<<self.n)-1,((0,0,0),)*self.n)

    def canonical(self,mask,offsets):
        if not mask:return 0,((0,0,0),)*self.n
        anchor=next(i for i in range(self.n) if mask>>i&1);origin=offsets[anchor]
        return mask,tuple(tuple(offsets[i][k]-origin[k] for k in range(3)) if mask>>i&1 else (0,0,0) for i in range(self.n))

    def legal(self,state,group,d):
        mask,offs=state
        for i in group:
            for j in range(self.n):
                if mask>>j&1 and j not in group and tuple(offs[j][k]-offs[i][k]-d[k] for k in range(3)) in self.forbidden[i,j]:return False
        return True

    def advance(self,state,group,d):
        mask,offs=state;out=list(offs)
        for i in group:out[i]=tuple(offs[i][k]+d[k] for k in range(3))
        return self.canonical(mask,out)

    def ray(self,state,i,d):
        mask,offs=state;axis=next(k for k in range(3) if d[k]);sign=d[axis]
        others=[j for j in range(self.n) if mask>>j&1 and i!=j]
        for j in others:
            rel=tuple(offs[j][k]-offs[i][k] for k in range(3))
            for v in self.forbidden[i,j]:
                if all(v[k]==rel[k] for k in range(3) if k!=axis) and (rel[axis]-v[axis])*sign>=1:return None
        if not others:return 2
        a=[c[axis]+offs[i][axis] for c in self.cells[i]];b=[c[axis]+offs[j][axis] for j in others for c in self.cells[j]]
        return max(1,max(b)-min(a)+2 if sign>0 else max(a)-min(b)+2)

    def groups(self,mask,max_group):
        ids=[i for i in range(self.n) if mask>>i&1]
        for size in range(1,min(max_group,len(ids)-1)+1):yield from combinations(ids,size)

    def mobility(self,state,max_group=None):
        return [(g,d) for g in self.groups(state[0],max_group or self.n-1) for d in DIRS if self.legal(state,g,d)]

    def recursive_key(self,state):
        active={i for i in range(self.n) if state[0]>>i&1}
        if len(active)<3:return None
        moves=self.mobility(state);keys=[]
        for i in active:
            if any(self.ray(state,i,d) is not None for d in DIRS) and moves and all(set(g)=={i} or set(g)==active-{i} for g,d in moves):keys.append(i)
        return self.ids[keys[0]] if len(keys)==1 else None

def _path(parents,state):
    out=[]
    while parents[state] is not None:
        prev,action=parents[state];out.append(action);state=prev
    return list(reversed(out))

def _describe(s,moves):
    state=s.start;levels=[];prep=0;units=0;order=[];prefix=0;recursive_open=True;groups=0
    for m in moves:
        idx=tuple(s.ids.index(p) for p in m['pieces']);axis='xyz'.index(m['axis']);sign=1 if m['distance']>0 else -1;d=tuple(sign if k==axis else 0 for k in range(3))
        if m['kind']=='prepare':
            prep+=abs(m['distance']);units+=abs(m['distance']);groups+=len(idx)>1
            for _ in range(abs(m['distance'])):state=s.advance(state,idx,d)
        else:
            if recursive_open:
                if prep==0 and s.recursive_key(state)==m['pieces'][0]:prefix+=1
                else:recursive_open=False
            order.append(m['pieces'][0]);levels.append(prep+1);prep=0;state=s.canonical(state[0]&~(1<<idx[0]),state[1])
    return {'removal_order':order,'level_profile':levels,'preparation_unit_moves':units,'group_preparations':groups,'recursive_prefix_depth':prefix,
            'level_definition':'unit preparatory translations plus one extraction per stage; complete path shortest in action count within searched bounds'}

def solve(recipe,max_nodes=50000,max_depth=40,radius=6,max_group=None,max_seconds=30,max_states=100000,first_only=False):
    if any(type(v) is not int or v<0 for v in (max_nodes,max_depth,radius)):raise ValueError('nodes, depth and radius must be nonnegative integers')
    if type(max_states) is not int or max_states<1:raise ValueError('max_states must be a positive integer')
    if not math.isfinite(max_seconds) or max_seconds<=0:raise ValueError('max_seconds must be finite and positive')
    s=Space(recipe);max_group=s.n-1 if max_group is None else max_group
    if type(max_group) is not int or not 1<=max_group<=s.n-1:raise ValueError('max_group must be in 1..piece_count-1')
    t0=time.monotonic();queue=deque([(s.start,0)]);parents={s.start:None};expanded=0;clipped={'depth':0,'radius':0};reason='frontier_exhausted'
    goal=s.r['goals'];order=goal.get('removal_order',[]);first=goal.get('first_key');initial=s.mobility(s.start,max_group)
    common={'schema':1,'recipe_hash':s.r['fingerprint'],'solver':'integer-axial-bfs-v1.0.1','bounds':{'max_nodes':max_nodes,'max_states':max_states,'max_depth':max_depth,'radius':radius,'max_group':max_group,'max_seconds':max_seconds},
            'initial_single_moves':sum(len(g)==1 for g,d in initial),'initial_group_moves':sum(len(g)>1 for g,d in initial),'motion_model':'integer axial translations, no rotation; extracted parts set aside'}
    found=None;capped=False
    while queue:
        if expanded>=max_nodes:reason='node_budget';break
        if time.monotonic()-t0>=max_seconds:reason='time_budget';break
        state,depth=queue.popleft();expanded+=1;mask,offs=state
        if depth>=max_depth:clipped['depth']+=1;continue
        stage=s.n-mask.bit_count();required=order[stage] if stage<len(order) else first if stage==0 else None
        strict=stage<goal.get('recursive_depth',0)
        if strict:
            key=s.recursive_key(state)
            if key is None or required is not None and key!=required:continue
            required=key
        for i in range(s.n):
            if not mask>>i&1 or required and s.ids[i]!=required:continue
            for d in DIRS:
                dist=s.ray(state,i,d)
                if dist is None:continue
                axis=next(k for k in range(3) if d[k]);action={'kind':'remove','pieces':[s.ids[i]],'axis':'xyz'[axis],'distance':dist*d[axis]}
                nxt=s.canonical(mask&~(1<<i),offs)
                if nxt not in parents:
                    if len(parents)>=max_states:reason='state_budget';capped=True;break
                    parents[nxt]=(state,action)
                    if first_only or not nxt[0]:found=nxt;break
                    queue.append((nxt,depth+1))
            if found is not None or capped:break
        if found is not None or capped:break
        if strict:continue
        for group in s.groups(mask,max_group):
            for d in DIRS:
                if not s.legal(state,group,d):continue
                nxt=s.advance(state,group,d)
                if any(abs(x)>radius for i,o in enumerate(nxt[1]) if mask>>i&1 for x in o):clipped['radius']+=1;continue
                if nxt in parents:continue
                if len(parents)>=max_states:reason='state_budget';capped=True;break
                axis=next(k for k in range(3) if d[k]);parents[nxt]=(state,{'kind':'prepare','pieces':[s.ids[i] for i in group],'axis':'xyz'[axis],'distance':d[axis]});queue.append((nxt,depth+1))
            if capped:break
        if capped:break
    result={**common,'status':'solved' if found is not None else 'unknown','reason':'certificate_found' if found is not None else reason,'expanded':expanded,'discovered':len(parents),'frontier':len(queue),'clipped':clipped,'elapsed_seconds':round(time.monotonic()-t0,6),'moves':_path(parents,found) if found is not None else []}
    if found is not None:
        result['metrics']=_describe(s,result['moves']);result['partial']=first_only
        result['targets']={'first_key':first,'removal_order':order,'min_first_level':goal.get('min_first_level',0),'recursive_depth':goal.get('recursive_depth',0)};result['targets_met']=None
    return result

def analyse(recipe,**limits):
    full=solve(recipe,**limits);first=solve(recipe,first_only=True,**limits)
    full['first_release']={k:first[k] for k in ('status','expanded','reason','clipped')}
    fr=full['first_release'];fr['minimum_level']=len(first['moves']) if first['status']=='solved' else None;fr['witness']=first['moves'];fr['minimum_proven']=first['status']=='solved' and not any(first['clipped'].values())
    fr['scope']='declared integer axial move set/group-size bound; unrestricted spatial minimum only when minimum_proven is true'
    if full['status']=='solved':
        g=recipe['goals'];full['targets_met']=fr['minimum_level'] is not None and (g.get('min_first_level',0)==0 or fr['minimum_proven'] and fr['minimum_level']>=g.get('min_first_level',0)) and full['metrics']['recursive_prefix_depth']>=g.get('recursive_depth',0)
    return full
