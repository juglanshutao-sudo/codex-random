"""Run python check.py <project>."""
import copy,json,sys
from pathlib import Path
from itertools import permutations
root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))
from engine import explore
from oracle import verify

def confirm(case):
    graph=explore(case); verify(case,graph)
    states=[tuple(map(int,p)) for p in graph['states']]
    def below(a,b):return a!=b and all(row.index(i)<=row.index(j) for row,i,j in zip(case['left'],a,b))
    covers=[(a,b) for a in states for b in states if below(a,b) and not any(below(a,c) and below(c,b) for c in states)]
    def name(a):return ''.join(map(str,a))
    def token(a,b):return '/'.join(f'{i}:{u}>{v}' for i,(u,v) in enumerate(zip(a,b)) if u!=v)
    start,=set(states)-{b for a,b in covers};end,=set(states)-{a for a,b in covers}
    paths=[]
    def visit(s,trace):
        if s==end: paths.append(trace)
        for a,b in covers:
            if a==s:visit(b,[*trace,token(a,b)])
    visit(start,[])
    assert {(name(a),token(a,b),name(b)) for a,b in covers}=={(e['source'],e['rotation'],e['target']) for e in graph['edges']}
    assert len(paths)==graph['paths'] and all(set(p)==set(graph['rotations']) for p in paths)
    order={(a,b) for a,b in permutations(graph['rotations'],2) if all(p.index(a)<p.index(b) for p in paths)}
    assert order==set(map(tuple,graph['precedes']))
    edges=set(covers)
    diamonds={(a,b,frozenset([c,d])) for a in states for b in states for c in states for d in states if c!=d and {(a,c),(c,b),(a,d),(d,b)}<=edges}
    reported={(tuple(map(int,d['start'])),tuple(map(int,d['end'])),frozenset(tuple(map(int,s)) for s in d['via'])) for d in graph['diamonds']}
    assert diamonds==reported
    print('states/edges/rotations/diamonds/paths',len(states),len(covers),len(graph['rotations']),len(diamonds),len(paths))
base=json.loads((root/'examples/diamond.json').read_text())
confirm(base)
changed=copy.deepcopy(base);changed['left'][0][1:3]=reversed(changed['left'][0][1:3]);confirm(changed)
left=[];right=[]
for i in range(6):
    j=i^1;tail=[k for k in range(6) if k not in [i,j]];left.append([i,j]+tail);right.append([j,i]+tail)
confirm(dict(left=left,right=right))
for field in ['edge label','paths','precedes','diamond end']:
    graph=explore(base)
    if field=='edge label':graph['edges'][0]['rotation']='0:0>0'
    if field=='paths':graph['paths']=37
    if field=='precedes':graph['precedes']=[tuple(graph['rotations'])]
    if field=='diamond end':graph['diamonds'][0]['end']='0000'
    try:print('mutation accepted',field,verify(base,graph))
    except (RuntimeError,ValueError,AssertionError) as exc:print('mutation rejected',field,exc)
