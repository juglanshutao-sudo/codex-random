"""Independent uniform-drive chain and shifts over an explicit padding halo."""
import gzip,hashlib,json,random,sys
from pathlib import Path
import numpy as np
from collections import Counter

def step(board,at,detail=False):
    t=np.pad(board,1); flat=t[1:-1,1:-1]
    row,col=divmod(at,len(board)); flat[row,col]+=1
    prof=[]; visits=np.zeros_like(flat)
    while (active:=flat>=4).any():
        if detail:
            prof.append(int(active.sum())); visits+=active
        flat-=4*active
        t[:-2,1:-1]+=active; t[2:,1:-1]+=active
        t[1:-1,:-2]+=active; t[1:-1,2:]+=active
    if not detail:return flat.copy()
    return [sum(prof),len(prof),int(t.sum()-flat.sum()),int(np.count_nonzero(visits)),max(prof,default=0)]

def trajectory(n,seed,count,registered=None):
    add=random.Random(seed); choose=random.Random(seed+104729)
    edge=[]; ins=[]
    for i in range(n*n):
        x,y=divmod(i,n)
        (edge if min(x,y,n-1-x,n-1-y)==0 else ins).append(i)
    board=np.full((n,n),3,dtype=np.int16)
    counts=Counter()
    for i in range(8*n*n+n*count):
        board=step(board,add.randrange(n*n))
        offset=i+1-8*n*n
        if offset<=0 or offset%n: continue
        sites=[choose.choice(edge),choose.choice(ins)]
        b,c=[step(board,at,True) for at in sites]
        if registered:
            row=registered[(n,seed,offset//n)]
            assert row['board_sha256']==hashlib.sha256(np.ascontiguousarray(board,dtype=np.uint8).tobytes()).hexdigest()
            for name,at,ms in zip(('edge','interior'),sites,(b,c)):
                assert row[name]['site']==list(divmod(at,n))
                assert [row[name][fld] for fld in ('size','duration','lost','area','peak')]==ms
        prod=(b[0]-c[0])*(b[1]-c[1])
        if b[0] and c[0] and prod:
            counts['comparable']+=1; counts['discordant']+=int(prod<0)
        counts['total']+=1
    return counts
def study(seeds,rows=None):
    for n in [7,11,15]:
        by=[trajectory(n,s,96,rows) for s in seeds]; print(n,dict(sum(by,Counter())),[(r['discordant'],r['comparable']) for r in by],flush=True)
source=json.load(gzip.open(Path(sys.argv[1])/'evidence/study.json.gz','rt'))
rows={(r['side'],r['seed'],r['index']):r for r in source['records']}
print('registered - halo independent comparison')
study([17,31,73,109],rows)
print('holdout seeds 257,263,269,271 (consecutive primes starting at 257)')
study([257,263,269,271])
sys.path.insert(0,sys.argv[1])
import study as author
rec=author.study([5],[-17,17],32)['records']
print('signed-seed duplicate snapshot hashes',sum(a['board_sha256']==b['board_sha256'] for a,b in zip(rec,rec[32:])),'of 32')
