"""Independent sequence and DP checks; command argument is the frozen source."""
import itertools
import json
import os
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
import compass

vec=(1,1j,-1,-1j)
def scores(path):
    z=sum(path)
    return int(abs(z.real)**2+abs(z.imag)**2),int(abs(sum(v*v for v in path)))
def cli(*args):
    return json.loads(subprocess.check_output([sys.executable,"-B","compass.py",*map(str,args)],cwd=root))
for n in range(1,8):
    freq=Counter()
    for path in itertools.product(vec,repeat=n):
        s=scores(path)
        assert s==scores(tuple(v*1j for v in path))
        freq[s]+=1
    tab=Counter()
    for counts,d,a,m in compass.outcomes(n):
        tab[d,a]+=m
        assert compass.statistics(counts[3:]+counts[:3])==(d,a)
    assert tab==freq
    tails=[{v:Fraction(sum(m for key,m in freq.items() if key[i]>=v),4**n) for v in {k[i] for k in freq}} for i in range(2)]
    assert tuple(tails)==compass.null_tails(n)
    actual=[sum(m for key,m in freq.items() if tails[i][key[i]]<=Fraction(1,20)) for i in range(2)]
    assert all(x/4**n<=0.05 for x in actual)
    print("n",n,"strings",sum(freq.values()),"joint scores",len(freq),"5% null rejections",actual)
r=cli("counts",4,0,4,0)
assert r["axis"]["p"]=="1/128" and r["direction"]["statistic"]==0
print("balanced 8:",r["direction"],r["axis"])

def weighted(n,weights):
    # Track net horizontal/vertical displacement and horizontal step count incrementally.
    states={(0,0,0):1}
    for _ in range(n):
        nxt=defaultdict(int)
        for (x,y,h),p in states.items():
            for (dx,dy),w in zip(((1,0),(0,1),(-1,0),(0,-1)),weights):
                if w:
                    nxt[x+dx,y+dy,h+abs(dx)]+=p*w
        states=nxt
    dist=Counter()
    for (x,y,h),p in states.items():
        dist[x*x+y*y,abs(2*h-n)]+=p
    return dist
def rate(dist,fair,alpha,ordinal):
    denominator=sum(fair.values())
    reject={key[ordinal] for key in fair if sum(v for u,v in fair.items() if u[ordinal]>=key[ordinal])*alpha.denominator<=denominator*alpha.numerator}
    return Fraction(sum(v for k,v in dist.items() if k[ordinal] in reject),sum(dist.values()))
for n in (3,12):
    fair=weighted(n,[1]*4)
    for q_num in (4,5,6,7,8):
        weights=[3*q_num,4,3*(8-q_num),4] # denominator 32; total horizontal 3/4
        alpha=Fraction(1,20)
        w=weighted(n,weights)
        expected=[rate(w,fair,alpha,i) for i in (0,1)]
        reported=cli("power",n,*[str(Fraction(x,32)) for x in weights])
        actual=[Fraction(reported[k]["power"]) for k in ("direction","axis")]
        assert expected==actual
        assert [rate(fair,fair,alpha,i) for i in range(2)]==[Fraction(reported[k]["size"]) for k in ("direction","axis")]
        print("alternative",n,str(Fraction(q_num,8)),"exact power",*map(str,expected),"actual size",reported["direction"]["size"],reported["axis"]["size"])
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable,"-B","study.py","--output",tmp],cwd=root,check=True)
    for name in ("grid.csv","tables-n8.csv"):
        assert (Path(tmp)/name).read_bytes()==(root/"evidence"/name).read_bytes()
        print("identical regenerated",name)
