"""Axial configuration geometry and public search entry points."""
from itertools import combinations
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

def solve(recipe,max_nodes=50000,max_depth=40,radius=6,max_group=None,max_seconds=30,max_states=100000,first_only=False,max_work=5000000):
    """Compatibility API; the same resumable engine runs a single search task."""
    from .search import SearchSession
    return SearchSession(recipe,mode='first' if first_only else 'full',max_nodes=max_nodes,
                         max_depth=max_depth,radius=radius,max_group=max_group,
                         max_seconds=max_seconds,max_states=max_states,max_work=max_work).run()

def analyse(recipe,**limits):
    """Complete disassembly and minimum-first-release analysis, in that order."""
    from .search import SearchSession
    return SearchSession(recipe,mode='analysis',**limits).run()
