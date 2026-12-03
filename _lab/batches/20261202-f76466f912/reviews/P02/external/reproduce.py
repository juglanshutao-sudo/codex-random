"""Run under Python, with cwd set to the pinned project snapshot."""
import itertools as it
import json
from collections import deque
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

def cli(p,*args):
    return json.loads(subprocess.check_output([sys.executable,'-B','lab.py','--input',str(p),*args]))

def reference(pref):
    left,right=pref['left'],pref['right']
    n=len(left); inds=range(n); stable={}
    for assignment in it.permutations(inds):
        free_of_blocks=all(not any(right[w].index(i)<right[w].index(assignment.index(w)) for w in left[i][:left[i].index(assignment[i])]) for i in inds)
        if free_of_blocks: stable[''.join(map(str,assignment))]=tuple(left[i].index(w) for i,w in enumerate(assignment))
    strict={(a,b) for a,b in it.permutations(stable,2) if all(u<=v for u,v in zip(stable[a],stable[b]))}
    edges={(a,b) for a,b in strict if not any((a,c) in strict and (c,b) in strict for c in stable)}
    return set(stable),edges

def check_graph(p):
    g=cli(p,'graph')
    ss,ee=reference(json.loads(p.read_text()))
    assert ss==set(g['states']) and ee=={(e['source'],e['target']) for e in g['edges']}
    return g
def check_routes(g,p):
    adj={}
    for a in g['edges']: adj.setdefault(a['source'],[]).append(a['target'])
    def chains(node):
        if node==g['end']: return [(node,)]
        return [(node,*rest) for v in adj[node] for rest in chains(v)]
    routes=chains(g['start'])
    assert len(routes)==g['paths']
    edge={(e['source'],e['target']):g['rotations'].index(e['rotation']) for e in g['edges']}
    def letters(path): return [str(edge[u,v]) for u,v in zip(path,path[1:])]
    hist={}
    for a in routes:
        dist={a:0}; q=deque([a])
        while q:
            top=q.popleft()
            for b in routes:
                if b not in dist and sum(u!=v for u,v in zip(top,b))==1: dist[b]=dist[top]+1; q.append(b)
        for b in routes:
            cert=cli(p,'connect','--from',*letters(a),'--to',*letters(b)); cursor=list(a)
            assert len(cert['steps'])==cert['swaps']==dist[b]
            for s in cert['steps']:
                i=s['position']
                assert cursor[i:i+3]==[s['start'],s['old_middle'],s['end']]
                cursor[i+1]=s['new_middle']
                assert tuple(cursor) in routes
            assert tuple(cursor)==b
            hist[dist[b]]=hist.get(dist[b],0)+1
    print(p.name, 'stable',len(g['states']),'covers',len(g['edges']),'paths',len(routes),'independent BFS distance frequencies',dict(sorted(hist.items())))
with TemporaryDirectory() as t:
    f=Path(t)/'independent.json'; rng=random.Random(904302)
    for n in (3,4,5):
        for _ in range(8):
            f.write_text(json.dumps({k:[rng.sample(range(n),n) for i in range(n)] for k in ('left','right')}))
            check_graph(f)
    print('24 additional random preference profiles, seed=904302, 1200 bijections independently enumerated')
    case=json.loads(Path('examples/diamond.json').read_text()); old=check_graph(Path('examples/diamond.json'))
    case['left'][0][1],case['left'][0][2]=case['left'][0][2],case['left'][0][1]; f.write_text(json.dumps(case)); new=check_graph(f)
    assert old['paths']==2 and new['paths']==1 and set(old['states'])-set(new['states'])=={'1032'}
    w=0; a=(1,0,3,2); assert case['left'][0].index(w)<case['left'][0].index(a[0]) and case['right'][w].index(0)<case['right'][w].index(a.index(w))
    print('Adjacent preference change deletes 1032; independently confirmed blocking pair L0/R0; paths 2 to 1')
    for n in ('cube','chain-product'):
        p=Path('examples')/(n+'.json'); check_routes(check_graph(p),p)
