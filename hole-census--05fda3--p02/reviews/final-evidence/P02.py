import json,subprocess,sys
from collections import Counter
from pathlib import Path

project=Path(sys.argv[1]); catalogue=Counter()
def record(cells,h):
    vertices=Counter((x+i,y+j) for x,y in cells for i,j in [(0,0),(1,0),(0,1),(1,1)])
    a=len(cells); b=sum(n<4 for n in vertices.values()); inside=sum(n==4 for n in vertices.values())
    catalogue[a,b,inside,h]+=1
for w in range(1,9):
    for h in range(1,9):
        base={(x,y) for x in range(w) for y in range(h)}; record(base,0)
        for u in range(1,w):
            for v in range(1,h):
                record({(x,y) for x,y in base if x<w-u or y<h-v},0)
        for u in range(1,w-1):
            for v in range(1,h-1):
                record({(x,y) for x,y in base if not(1<=x<=u and 1<=y<=v)},1)
        if w>=5 and h>=3:
            record(base-{(1,1),(3,1)},2)
checks=[(None,24,None),(20,None,None),(None,None,12),(32,32,None),(32,32,16),(None,32,16),(1000,None,None),(13,24,0)]
for obs in checks:
    args=[sys.executable,'-B',str(project/'witnesses.py'),'--side','8']
    for flag,v in zip(('--area','--boundary','--interior'),obs):
        if v is not None: args.extend([flag,str(v)])
    response=json.loads(subprocess.check_output(args))
    expected=Counter()
    for key,n in catalogue.items():
        if all(x is None or key[j]==x for j,x in enumerate(obs)): expected[key[-1]]+=n
    assert sorted(expected)==response['holes_observed'] and sum(expected.values())==response['matching_designs']
    print(obs,'matches',sum(expected.values()),'by h',dict(expected))
print('unit-cell shapes independently tallied:',sum(catalogue.values()))
