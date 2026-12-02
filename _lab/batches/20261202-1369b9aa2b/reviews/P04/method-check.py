import orbit
from experiment import workloads
from math import gcd
from pathlib import Path
import json

original=orbit.modpower
def meter(b,e,m,c):
    c["exponent_halvings"] += e.bit_length()
    return original(b,e,m,c)

def shape(a,q,b):
    q=abs(q)//gcd(a,q)
    r=1%q
    seen={}
    while r and r not in seen:
        seen[r]=len(seen)
        r=(r*b)%q
    return (seen[r],len(seen)-seen[r]) if r else (len(seen),0)

rows=[json.loads(s) for s in Path("evidence/v1-experiment.jsonl").read_text().splitlines()]
for r in rows:
    if "query" not in r: continue
    q=r["query"]
    assert shape(q["num"],q["den"],q["base"])==tuple(r["shape"])
print("file shapes independently matched",sum("query" in r for r in rows))
for sample,pairs in workloads().items():
    inp=[dict(base=10,num=a,den=q) for a,q in pairs]
    for fn in (original,meter):
        orbit.modpower=fn
        r=orbit.run(inp,"shared")
        print(sample,fn.__name__,r["total"],r["sign_reversals"])
for den in range(3,500):
    inp=[dict(base=10,num=1,den=den)]
    deltas=[]
    for fn in (original,meter):
        orbit.modpower=fn
        t=orbit.run(inp,"shared")["total"]
        deltas.append(t["order"]-t["walk"])
    if deltas[0]<0<deltas[1]:
        print("single query 1/q, q",den,"order minus walk",deltas)
        break
