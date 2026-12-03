"""Independent unit-assignment enumeration, tariff tie counts and cycle ledger."""
import itertools
import json
import random
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

rng=random.Random(904)
def cli(prog,*args):
    return json.loads(subprocess.check_output([sys.executable,"-B",prog,*map(str,args)]))
down=up=checked=steps=instances=0
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/"case.json"
    matrices=[json.loads(p.read_text()) for p in sorted(Path("examples").glob("*.json"))]
    for _ in range(12):
        supply=[2,1,1]; demand=[1,1,2]
        matrices.append(dict(costs=[[rng.randrange(-4,6) for _ in demand] for _ in supply],supply=supply,demand=demand))
    for case in matrices:
        c=case["costs"];m=len(c[0]);a=case["supply"];b=case["demand"];n=len(c)
        src=[i for i,v in enumerate(a) for _ in range(v)]
        dest=[j for j,v in enumerate(b) for _ in range(v)]
        if len(src)>7 or len(src)!=len(dest):continue
        instances+=1
        tables=set()
        for perm in set(itertools.permutations(dest)):
            cnt=Counter(zip(src,perm));tables.add(tuple(cnt[(i,j)] for i in range(n) for j in range(m)))
        def base(v):return sum(v[i*m+j]*c[i][j] for i in range(n) for j in range(m))
        i,j=rng.randrange(n),rng.randrange(m)
        f.write_text(json.dumps(case))
        env=cli("tariffs.py",f,"--cell",i,j)
        ends=sorted({F(v) for band in env['bands'] for v in [band['start'],band['end']] if v is not None})
        fees={F(0),F(1,7),F(9,2),F(21),*ends,*[(u+v)/2 for u,v in zip(ends,ends[1:])],ends[-1]+F(1,11)}
        for x in sorted(fees):
            best=min(base(v)+v[i*m+j]*x for v in tables)
            wins=[v for v in tables if base(v)+v[i*m+j]*x==best]
            q=cli("tariffs.py",f,"--cell",i,j,"--at",x)['query']
            assert F(q['optimum_cost'])==best and q['equal_best_tables']==len(wins)
            assert set(q['volumes'])=={v[i*m+j] for v in wins};checked+=1
        full=cli("freight.py",f)
        current=[list(row) for row in full['northwest']['table']]
        for s in full['cycle_path']:
            before=base(sum(current,[]));assert before==s['cost_before']
            for v in s['cells']:current[v['row']][v['col']]+=s['units']*v['change_per_unit']
            after=base(sum(current,[]));assert after==s['cost_after']
            down+=after<before;up+=after>before;steps+=1
            assert min(sum(current,[]))>=0 and list(map(sum,current))==a and list(map(sum,zip(*current)))==b
        assert current==full['optimum']['table']
print("unique feasible integer tables counted via unit permutations:",instances,"instances")
print("exact endpoint/rational/interior optimal cost, volumes, tie counts: verified",checked,"queries")
print("cycle steps checked:",steps,"strictly descending",down,"increasing",up)
