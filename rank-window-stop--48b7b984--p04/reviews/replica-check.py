"""Whole-history decision tree independent of time/rank value compression."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import permutations
from math import comb, factorial
from pathlib import Path
import subprocess
import sys
import tempfile
root=Path(sys.argv[1]).resolve()
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
import stop
cell_count=0
perm_count=0
threshold_count=0
for n in range(1,9):
    full=factorial(n)
    perms=list(permutations(range(1,n+1)))
    histories={}
    observations=defaultdict(lambda:[0]*(n+1))
    # Map complete observed rank history to histogram of the current absolute card's rank.
    hist=defaultdict(lambda:[0]*(n+1))
    bases=[]
    for perm in perms:
        history=()
        for t,v in enumerate(perm,1):
            r=1+sum(u<v for u in perm[:t-1])
            history=history+(r,)
            hist[history][v]+=1
            observations[t,r][v]+=1
        histories[perm]=history
        bases.append([next((perm[j] for j in range(s,n-1) if history[j]==1),perm[-1]) for s in range(n)])
    perm_count+=len(perms)
    out=[]
    for k in range(1,n+1):
        result=stop.solve(n,k)
        child=defaultdict(int)
        pick={}
        for h in sorted(hist,key=len,reverse=True):
            now=sum(hist[h][1:k+1])
            # Integer counts of winning compatible permutations under each next possible relative rank.
            wait=child[h]
            take=len(h)==n or now>=wait
            pick[h]=take
            child[h[:-1]]+=now if take else wait
        opt=F(child[()],full)
        assert opt==result.optimal
        counts=[sum(row[s]<=k for row in bases) for s in range(n)]
        threshold_count+=n
        assert [F(x,full) for x in counts]==result.records
        best=F(max(counts),full)
        s=counts.index(max(counts))
        bins=[0]*4
        for i,p in enumerate(perms):
            h=histories[p]
            chosen=next(j for j in range(n) if pick[h[:j+1]])
            model=next(j for j in range(n) if h[j]<=result.cutoff[j+1])
            assert chosen==model
            bins[2*(p[chosen]<=k)+(bases[i][s]<=k)]+=1
        for (t,r),hh in observations.items():
            ref=F(sum(hh[1:k+1]),sum(hh))
            hyper=F(sum(comb(k,x)*comb(n-k,t-x) for x in range(max(r,t-(n-k)),min(k,t)+1)),comb(n,t))
            assert ref==hyper==result.rewards[t][r]
            cell_count+=1
        if k==1 or k==n: assert opt==best
        if k==n: assert opt==1
        gap=opt-best
        out.append(str(gap))
        if (n,k) in ((3,1),(4,2),(4,3),(5,2)):
            print("n,k",n,k,"optimal",opt,"best-record",best,"paired [neither,record-only,opt-only,both]",bins)
    print("N",n,"perms",full,"exact gaps, k=1..N",out)
print("total permutations",perm_count,"reward cells",cell_count,"record thresholds",threshold_count)
with tempfile.TemporaryDirectory() as temp:
    subprocess.run([sys.executable,"-B","audit.py",temp],cwd=root,check=True)
    for p in Path(temp).glob("*.csv"):
        assert p.read_bytes()==(root/"evidence/v1"/p.name).read_bytes()
        print("matched author grid",p.name)
    for name in ("n5-optimal-only","n5-record-only"):
        text=subprocess.check_output([sys.executable,"-B","stop.py","replay",f"examples/{name}.json"],cwd=root,text=True)
        print(name,*text.splitlines()[-2:])
