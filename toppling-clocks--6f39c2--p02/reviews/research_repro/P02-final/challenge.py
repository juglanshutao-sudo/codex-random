"""Exhaustive forward burning and independent Wilson walk/ensemble replay."""
from collections import Counter,deque
from itertools import product
from pathlib import Path
from random import Random
import hashlib,json,subprocess,sys
from scipy.stats import chisquare
base=Path(sys.argv[1]);sys.path.insert(0,str(base))
import equilibrium as author

def edges(n):
    sink=n*n
    result=[]
    for i in range(sink):
        r,c=divmod(i,n)
        adj=[rr*n+cc for rr,cc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)) if 0<=rr<n and 0<=cc<n]
        result.append(tuple(adj+[sink]*(4-len(adj))))
    return result

def forward(board,ed):
    # Synchronous fire from sink until no new vertex can burn. Pick the h-th
    # eligible edge in the correct parallel burn layer, including labeled sinks.
    N=len(ed); prev={N}; un=set(range(N)); p=[None]*N
    while un:
        this=set()
        for i in un:
            need=sum(x in un for x in ed[i])
            if board[i]<need:continue
            choices=[di for di,node in enumerate(ed[i]) if node in prev]
            p[i]=choices[board[i]-need]
            this.add(i)
        if not this:return None
        un-=this;prev=this
    return tuple(p)

def wilson(ed,rng):
    # Explicitly erase the loop at the moment the vertex is revisited.
    N=len(ed); tree={N}; parent=[None]*N
    for first in range(N):
        if first in tree:continue
        path=[first];labels=[]
        while path[-1] not in tree:
            curr=path[-1];di=rng.randrange(4);nxt=ed[curr][di]
            if nxt in path:
                cut=path.index(nxt)
                path,labels=path[:cut+1],labels[:cut]
            else:path.append(nxt);labels.append(di)
        for i,d in zip(path,labels):parent[i]=d;tree.add(i)
    return tuple(parent)

def invert(ed,p):
    # BFS from sink on children, independent of following each parent to root.
    N=len(ed); children=[[] for i in range(N+1)];layer={N:0};order=[N]
    for i,d in enumerate(p):children[ed[i][d]].append(i)
    for i in order:
        for ch in children[i]:order.append(ch);layer[ch]=layer[i]+1
    assert len(order)==N+1
    height=[]
    for i in range(N):
        h0=sum(layer[v]>=layer[i] for v in ed[i])
        d=sum(layer[v]==layer[i]-1 for v in ed[i][:p[i]])
        height.append(h0+d)
    return height

def metric(b,i,ed):
    h=b[:]+[0];h[i]+=1;prof=[]
    while True:
        active=[i for i,x in enumerate(h[:-1]) if x>=4]
        if not active:break
        prof.append(len(active))
        for i in active:
            h[i]-=4
            for j in ed[i]:h[j]+=1
    return sum(prof),len(prof)

for n in (1,2,3):
    ed=edges(n); assert list(author.wired_edges(n))==ed
    unique=set();rec=0
    for b in product(range(4),repeat=n*n):
        p=forward(b,ed)
        if p is None: continue
        rec+=1
        assert p not in unique and list(b)==author.recurrent_board(ed,p)
        unique.add(p)
    print('forward burn',n,'stable boards',4**(n*n),'bijections',rec,flush=True)
    if n==2:
        rng=Random(20261202);counts=Counter(tuple(author.wilson(ed,rng)) for _ in range(38400))
        assert set(counts)==unique
        stat,prob=chisquare(list(counts.values()));print('Wilson 2x2 empirical',len(counts),'labeled tree outcomes; chi-square',round(stat,3),'df 191; p',round(prob,4))
for row in json.loads((base/'evidence/equilibrium.json').read_text()):
    n=row['side']; ed=edges(n); N=n*n; rng=Random(row['seed']);counts=Counter();edge_longer=0
    boundary=[i for i,dirs in enumerate(ed) if N in dirs]
    interior=[i for i,dirs in enumerate(ed) if N not in dirs]
    for _ in range(row['samples']):
        p=wilson(ed,rng);b=invert(ed,p)
        assert forward(b,ed)==p
        a,x=metric(b,rng.choice(boundary),ed);c,y=metric(b,rng.choice(interior),ed)
        key=('both_zero' if a==c==0 else 'edge_zero' if not a else 'interior_zero' if not c else 'both_tie' if (a,x)==(c,y) else 'size_tie' if a==c else 'duration_tie' if x==y else 'discordant' if (a-c)*(x-y)<0 else 'concordant')
        counts[key]+=1;edge_longer+=int(key=='discordant' and x>y)
    assert dict(counts)==row['outcomes'] and edge_longer==row['edge_longer_discordances']
    print('independently reproduced',n,row['samples'],'discordant',counts['discordant'],'comparable',counts['discordant']+counts['concordant'],'edge-longer',edge_longer,flush=True)
for seed_values,rc in [(['-17','17'],2),(['0','17'],0)]:
    cmd=[sys.executable,'-B',str(base/'study.py'),'--sizes','5','--samples','32','--seeds',*seed_values]
    r=subprocess.run(cmd,capture_output=True,text=True)
    assert r.returncode==rc
    print('seeds',seed_values,'return',rc,(r.stderr or r.stdout).strip().splitlines()[-1])
