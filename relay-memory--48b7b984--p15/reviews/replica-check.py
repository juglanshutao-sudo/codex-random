"""Independent exact endpoint and analytic-integral oracle for relay ensembles."""
from fractions import Fraction as F
from itertools import product
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(sys.argv[1]).resolve()
sys.dont_write_bytecode=True
sys.path.insert(0,str(root))
import relay
# Shared switching fields, rational weights, separated thresholds and partial nested loops.
spec=[(-1,1,F(2,3)),(0,1,F(4,5)),(0,F(3,2),F(3,5)),(F(-1,2),2,2)]
rels=tuple(relay.Relay(str(i),lo,hi,w) for i,(lo,hi,w) in enumerate(spec))
def endpoint(ensemble,path):
    state=[False]*len(ensemble)
    total=F()
    baseline=F()
    for a,b in zip(path,path[1:]):
        for j,(lo,hi,w) in enumerate(ensemble):
            s=state[j]
            if b>a and not s:
                switch=min(b,max(a,hi))
                total+=w*(a+b-2*switch)
            elif b<a and s:
                switch=max(b,min(a,lo))
                total+=w*(2*switch-a-b)
            else:
                total+=(w if s else -w)*(b-a)
            if b>=hi: state[j]=True
            elif b<=lo: state[j]=False
    h=path[-1]
    for lo,hi,w in ensemble:
        up=w if h>=hi else -w
        down=-w if h<=lo else w
        baseline+=F(up+down,2)
    return "".join(str(int(i)) for i in state),sum((w if s else -w) for (_,_,w),s in zip(ensemble,state)),baseline,total
levels=[-2,-1,0,1,2]
histories=prefixes=extended=deleted=0
for tail in product(levels,repeat=4):
    p=(-3,)+tail
    ends,events=relay.trace(rels,p)
    histories+=1
    for j,e in enumerate(ends):
        oracle=endpoint(spec,p[:j+1])
        assert (e["bits"],F(e["M"]),F(e["baseline"]),F(e["integral"]))==oracle
        assert e["bits"]==e["replay"] and e["hamming"]==0
        # Check every emitted group at its actual field, including simultaneous switches.
        for event in (row for row in events if row["step"]==j):
            q=p[:j]+(F(event["field"]),)
            expected=endpoint(spec,q)
            assert (event["bits"],F(event["M"]),F(event["integral"]))==(expected[0],expected[1],expected[3])
        prefixes+=1
    stack=list(map(F,ends[-1]["stack"].split()))
    if any(e["erased_pairs"] for e in ends): deleted+=1
    for follow in levels:
        reconstructed=endpoint(spec,[-3]+stack+[follow])[0]
        assert reconstructed==endpoint(spec,p+(follow,))[0]
        extended+=1
print("new histories",histories,"prefixes",prefixes,"subsequent probes",extended,"histories with erasure",deleted,"disagreements 0")
p=(-3,3,0,F(3,2),1,F(3,2),0,4)
ends,_=relay.trace(rels,p)
for i,j in [(3,5),(2,6)]:
    assert ends[i]["bits"]==ends[j]["bits"]
    print("nested",i,j,ends[i]["bits"],ends[j]["bits"])
for follow in product(levels,repeat=2):
    pn=p+follow
    simple=(-3,4)+follow
    assert relay.trace(rels,pn)[0][-1]["bits"]==relay.trace(rels,simple)[0][-1]["bits"]==endpoint(spec,pn)[0]
print("25 two-step futures after wiping original maxima",ends[-1]["stack"],"all coherent")
two=[(0,2,1),(1,3,1)]
for p in [(-1,F(3,2)),(-1,4,F(3,2))]:
    print("two-relay same-field",p,"bits, M, baseline, integral",endpoint(two,p))
for p in [(-3,2,0,1,0),(-3,2,0,2,0)]:
    x=endpoint([(0,2,1)],p)
    area=abs(x[-1]-endpoint([(0,2,1)],p[:3])[-1])
    print("single-relay window",p[2:],"absolute area",area)
with tempfile.TemporaryDirectory() as tmp:
    for name in ("two","nested"):
        dest=Path(tmp)/name
        subprocess.run([sys.executable,"-B","relay.py",f"inputs/{name}.json",str(dest)],cwd=root,check=True,stdout=subprocess.DEVNULL)
        ref=root/"evidence"/("demo" if name=="nested" else name)
        for f in dest.iterdir():
            assert f.read_bytes()==(ref/f.name).read_bytes()
        print("CLI identical",name,*sorted(x.name for x in dest.iterdir()))
    dest=Path(tmp)/"grid"
    proc=subprocess.check_output([sys.executable,"-B","study.py",str(dest)],cwd=root,text=True)
    for f in dest.iterdir():
        assert f.read_bytes()==(root/"evidence/grid"/f.name).read_bytes()
    print("grid replay identical",proc.strip())
