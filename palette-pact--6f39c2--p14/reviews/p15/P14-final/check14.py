import itertools, json, random, subprocess, sys
from pathlib import Path
source = Path(sys.argv[1])
def cli(text):
    return subprocess.run([sys.executable, "-B", str(source/"palette.py"), "-"],input=text,text=True,capture_output=True)
bad='{"tokens":{"x":{"original":"#ffffff"}},"edges":[{"id":"e","a":"x","b":"x","min":1e999999999999999999999}]}'
p=cli(bad)
print("exponent:",p.returncode,p.stderr.strip().splitlines()[-1])

for count in [4,8,12]:
    theme={"tokens":{"paper":{"original":"#ffffff","locked":True}},"edges":[]}
    for i in range(count):
        name=f"label{i}"
        theme["tokens"][name]={"original":"#808080","candidates":["#607080","#807060"]}
        theme["edges"].append({"id":name,"a":name,"b":"paper","min":4.5})
    result=json.loads(cli(json.dumps(theme)).stdout)
    assert set(result["colors"].values())=={"#ffffff","#607080"}
    assert result["cost"]==1280*count
    print("tied-star",count,"nodes",result["full_graph_nodes"],"cost",result["cost"])

def channels(c):
    return tuple(int(c[i:i+2],16) for i in (1,3,5))
def lum(c):
    s=[v/255 for v in channels(c)]
    return sum(w*(i/12.92 if i<.04045 else ((i+.055)/1.055)**2.4) for w,i in zip([.2126,.7152,.0722],s))
def valid(mapping,edges):
    for edge in edges:
        a,b=sorted((lum(mapping[edge['a']]), lum(mapping[edge['b']])))
        if (b+.05)/(a+.05)<edge['min']:
            return False
    return True
count=conflicts=candidates=0
for seed in range(101,132):
    rand=random.Random(seed)
    domain=['#101112','#808080','#a0653f','#7bad92','#dfd9dd','#e00684']
    ts={name:dict(original=rand.choice(domain),candidates=rand.sample(domain,2),weight=rand.randrange(1,6)) for name in 'abcd'}
    ts['a']['locked']=True
    edges=[dict(id=str(i),a=rand.choice('abcd'),b=rand.choice('abcd'),min=rand.choice([1.15,1.8,3.01,4.8])) for i in range(4)]
    ds=[sorted({x['original']} | (set() if x.get('locked') else set(x['candidates']))) for x in ts.values()]
    maps=[dict(zip(ts,vals)) for vals in itertools.product(*ds)]
    candidates+=len(maps)
    solution=json.loads(cli(json.dumps(dict(tokens=ts,edges=edges))).stdout)
    opts=[]
    for m in maps:
        if valid(m,edges):
            cost=sum(ts[n]['weight']*sum((a-b)**2 for a,b in zip(channels(c),channels(ts[n]['original']))) for n,c in m.items())
            opts.append((cost,tuple(m.values())))
    if opts:
        assert min(opts)==(solution['cost'],tuple(solution['colors'][n] for n in ts))
    else:
        conflicts+=1
        core=[e for e in edges if e['id'] in solution['conflict']]
        assert not any(valid(m,core) for m in maps)
        for e in core:
            witness=solution['deletion_witnesses'][e['id']]
            assert witness in maps and valid(witness,[x for x in core if e!=x])
    count+=1
print("independent full domains",count,"cases",candidates,"mappings",conflicts,"infeasible cores checked")
