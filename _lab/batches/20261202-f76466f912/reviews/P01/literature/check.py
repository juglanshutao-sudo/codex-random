"""Run with the reviewed project as the working directory."""
import collections, itertools, json, subprocess
def key(blocks):
    return tuple(sorted(tuple(sorted(v)) for v in blocks.values()))
def breakdown(edges,labels):
    return min(sum((i in s)!=(j in s) for i,j in edges) for n in range(1,len(labels))
               for s in itertools.combinations(labels,n))
spec=json.load(open("examples/bridge.json"))
blocks=spec["blocks"]
counts=collections.Counter()
for (i,l),(j,r) in itertools.combinations(blocks.items(),2):
    for a,b in itertools.product(l,r):
        if a in r or b in l: continue
        c={k:list(v) for k,v in blocks.items()}
        c[i][l.index(a)]=b
        c[j][r.index(b)]=a
        counts[key(c)]+=1
frontier=json.loads(subprocess.check_output(["python","-B","aftershock.py","frontier","examples/bridge.json","--pair","A","D","--json"]))
outcomes={key(d["blocks"]):d for d in frontier["outcomes"]}
v={k:breakdown(k,spec["treatments"]) for k in counts}
assert set(v)==set(outcomes)
assert all((v[k]>=2)==d["robust"] for k,d in outcomes.items())
print("baseline min cut",v[key(blocks)],"cut frequencies",dict(collections.Counter(v.values())))
print("successful actions",sum(counts[k] for k in counts if v[k]>=2),"/",sum(counts.values()),"robust designs",sum(s>=2 for s in v.values()),"/",len(v))
print("original multiplicity",counts[key(blocks)],"multiplicity frequencies",dict(collections.Counter(counts.values())))
if "multiplicity" in next(iter(outcomes.values())):
    assert all(outcomes[k]["multiplicity"]==counts[k] for k in counts)
