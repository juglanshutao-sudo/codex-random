import collections
import json
import random
import subprocess
import sys
from pathlib import Path
root = Path(sys.argv[1])
exe = [sys.executable, '-B', str(root/'hemisphere.py')]
def run(faces):
    p = subprocess.run(exe+['-','--format','json','--json'],input=json.dumps(faces),text=True,capture_output=True,check=True)
    return json.loads(p.stdout)['components'][0]
def edge(v,w):
    return tuple(sorted((v,w)))
def edges(f):
    return list(zip(f,f[1:]+f[:1]))
def tiled(w,h,twist=False):
    def v(i,j):
        if twist and j==h:
            i = -i
        return i%w + w*(j%h)
    return [[v(x,y),v(x+1,y),v(x+1,y+1),v(x,y+1)] for y in range(h) for x in range(w)]
def verify(faces,chi,bounds,orientable,genus,seed):
    rng = random.Random(seed)
    labels = list({v for f in faces for v in f})
    renamed = rng.sample(range(len(labels)*4),len(labels))
    m = dict(zip(labels,renamed))
    shuffled = [[m[v] for v in face[::rng.choice((-1,1))]] for face in faces]
    rng.shuffle(shuffled)
    c = run(shuffled)
    assert (c['manifold'],c['chi'],len(c['boundary_loops']),c['orientable'],c['genus']) == (True,chi,bounds,orientable,genus)
    incidence = collections.defaultdict(list)
    for k,face in enumerate(shuffled):
        for a,b in edges(face):
            incidence[edge(a,b)].append((k,a,b))
    seen = collections.Counter()
    for loop in c['boundary_loops']:
        assert loop[0]==loop[-1]
        seen.update(edge(a,b) for a,b in zip(loop,loop[1:]))
    assert seen==collections.Counter(k for k,l in incidence.items() if len(l)==1)
    if orientable:
        flip = set(c['flip_faces'])
        assert len(flip)<=len(faces)//2
        for ((i,a,b),(j,c0,d)) in (v for v in incidence.values() if len(v)==2):
            assert ((i in flip) ^ (j in flip)) == (a==c0)
    else:
        steps = c['conflict_cycle']
        assert sum(s['xor'] for s in steps)%2
        for s,t in zip(steps,steps[1:]+steps[:1]):
            assert s['to']==t['from']
            (i,a,b),(j,c0,d) = incidence[tuple(s['edge'])]
            assert {i,j}=={s['from'],s['to']} and s['xor']==int(a==c0)
a=tiled(7,6)
holes=[q for i,q in enumerate(a) if i not in (8,11,31)]
# Remove one quad from each of two separate tori and identify the two boundary 4-cycles.
b=[[v+100 for v in f] for f in tiled(6,5)]
bridge=dict(zip(b[0],a[0][::-1]))
double=a[1:]+[[bridge.get(v,v) for v in f] for f in b[1:]]
for seed in (13,29,51,900):
    verify(double,-2,0,True,2,seed)
    verify(holes,-3,3,True,1,seed)
    verify(tiled(7,6,True),0,0,False,None,seed)
pinch=run([[0,1,2],[0,3,4],[0,5,6]])
assert (pinch['manifold'],pinch['orientable'],pinch['genus'])==(False,None,None)
assert pinch['bad_vertices']==[dict(vertex=0,fans=[[0],[1],[2]],degree_one=[1,2,3,4,5,6],branch_degrees=[])]
print('12 relabelled/reversed genus-2, three-hole torus, Klein bottle probes; all boundary/flip/conflict certificates replayed. Three-fan pinch detected.')
bad='v 1_0 0 0\nv 0 1 0\nv 0 0 1\nf -3 -2 -1\n'
p=subprocess.run(exe+['-','--format','obj','--require','manifold'],input=bad,text=True,capture_output=True)
print(f'malformed OBJ coordinate 1_0 accepted? exit={p.returncode} / '+p.stdout.splitlines()[0])
huge={'vertices':[[10**400,0],[0,1],[1,0]],'faces':[[0,1,2]]}
p=subprocess.run(exe+['-','--format','json','--json'],input=json.dumps(huge),text=True,capture_output=True)
print(f'finite integer coordinate 10^400: exit={p.returncode} {p.stderr.strip()}')
