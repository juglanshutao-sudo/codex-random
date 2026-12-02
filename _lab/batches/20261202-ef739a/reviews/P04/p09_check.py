"""Run with the P04 project directory as working directory."""
import json
from collections import defaultdict
from statistics import mean
def pack(row, best):
    a=row["items"]; capacity=row["capacity"]; rem=[]
    for val in sorted(a,reverse=True):
        free=[i for i,r in enumerate(rem) if r>=val]
        if free:
            i=min(free,key=rem.__getitem__) if best else free[0]
            rem[i]-=val
        else:
            rem.append(capacity-val)
    return len(rem)
def check(r):
    n=len(r["items"])
    counts=[]
    for field in ("ffd","bfd","witness"):
        b=r[field] if field=="witness" else r[field]["bins"]
        assert sorted(i for group in b for i in group)==list(range(n))
        assert all(sum(r["items"][i] for i in group)<=r["capacity"] for group in b)
        counts.append(len(b))
    assert counts==[pack(r,False),pack(r,True),r["upper"]]
    assert r["upper"]==r["lower"]
    return counts
groups=defaultdict(list)
for line in open("evidence/cases.jsonl"):
    r=json.loads(line); f,b,opt=check(r)
    assert f==b
    groups[r["family"]].append(f-opt)
print({k:(len(v),mean(v),max(v)) for k,v in groups.items()})
for name,r in json.load(open("evidence/hunt.json"))["seeded"]["first"].items():
    print(name,r["id"],check(r))
