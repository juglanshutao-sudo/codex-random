"""Run from the root of the P01 archive. Independent study census and extra audit controls."""
import csv
import itertools
import random
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from rates import Cell,Row,audit

def sgn(x):
    return "positive" if x>0 else "negative" if x<0 else "zero"

key = ("a1","a2","b1","b2")
seen = set()
conf = {k:Counter() for k in ("bounds","zero_fill","available_case")}
with open("data/trials.csv") as stream:
    for row in csv.DictReader(stream):
        raw = [int(row[k]) for k in key]
        rates=[F(v,4) for v in raw]
        w=F(int(row["weight1_quarters"]),4)
        weights=(w,1-w,w,1-w)
        m=key.index(row["mask"])
        def score(v):
            return sum(x*y for x,y in zip(v[:2],weights[:2]))-sum(x*y for x,y in zip(v[2:],weights[2:]))
        truth = score(rates)
        z=rates.copy(); z[m]=0
        o=rates.copy(); o[m]=1
        lo,hi=sorted((score(z),score(o)))
        ac=[]
        for group in ((0,1),(2,3)):
            ii=[i for i in group if i!=m]
            ac.append(sum(weights[i]*rates[i] for i in ii)/sum(weights[i] for i in ii))
        calls=(sgn(lo) if sgn(lo)==sgn(hi) else "abstain",sgn(score(z)),sgn(ac[0]-ac[1]))
        assert (truth,lo,hi)==tuple(F(row[k]) for k in ("truth","lower","upper"))
        assert (lo,hi)==tuple(F(row[k]) for k in ("oracle_lower","oracle_upper"))
        for k,v in zip(conf,calls):
            assert v==row[k+"_call"]
            conf[k]["abstain" if v=="abstain" else "correct" if v==sgn(truth) else "wrong"]+=1
        rec=(*raw,w,m)
        assert rec not in seen
        seen.add(rec)
assert len(seen)==7500
print("grid",len(seen),conf)
rng=random.Random(70217)
complete=0; corners=0
for _ in range(400):
    count=rng.randrange(1,5)
    weights=[rng.randrange(0,8) for _ in range(count)]
    weights[-1]=max(1,weights[-1])
    gr=[]
    for j in range(2):
        totals=[rng.randrange(0,16) for _ in range(count)]
        gr.append([Cell(rng.randint(0,n),n) for n in totals])
    obs=[Row(str(i),F(weights[i]),gr[0][i],gr[1][i]) for i in range(count)]
    got=audit(obs)
    missing=[(g,i) for g in range(2) for i,c in enumerate(gr[g]) if not c.total]
    vals=[]
    for corner in itertools.product((0,1),repeat=len(missing)):
        pp=dict(zip(missing,corner))
        means=[sum(w*(gr[g][i].rate if gr[g][i].total else pp[g,i]) for i,w in enumerate(weights))/F(sum(weights)) for g in range(2)]
        vals.append(means[0]-means[1])
        corners+=1
    assert (min(vals),max(vals))==(got["standardized"]["lower"],got["standardized"]["upper"])
    if not missing:
        crude=[F(sum(c.events for c in grp),sum(c.total for c in grp)) for grp in gr]
        assert crude[0]-crude[1]==sum(got["kitagawa"].values())
        complete+=1
print("extra randomized tables=400; corner completions",corners,"complete closures",complete)
