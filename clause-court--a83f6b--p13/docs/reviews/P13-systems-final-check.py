"""Run with the pinned P13 project directory as argument."""
from itertools import combinations,product
from pathlib import Path
import json,subprocess,sys,tempfile
P=Path(sys.argv[1]).resolve()
clauses=[(1,),(1,),(-1,2),(-2,),(-1,3),(-3,),(4,),(-4,),(),(2,-2)]
all_rows=list(product((False,True),repeat=4))
def satisfies(c,m): return any((l>0)==m[abs(l)-1] for l in c)
def sat(ids):return any(all(satisfies(clauses[i-1],m) for i in ids) for m in all_rows)
subsets=tuple(ids for k in range(11) for ids in combinations(range(1,11),k))
cores={ids for ids in subsets if not sat(ids) and all(sat([p for p in ids if p!=drop]) for drop in ids)}
print('independent all-core truth table',sorted(cores))
def run(*args,rc=0):
    p=subprocess.run([sys.executable,'-B','court.py',*map(str,args)],cwd=P,capture_output=True,text=True)
    print(*args,p.returncode,(p.stderr or p.stdout).strip().splitlines()[0]);assert p.returncode==rc
with tempfile.TemporaryDirectory() as d:
    root=Path(d);src=root/'review.cnf'
    src.write_text('p cnf 4 10\n'+'\n'.join(' '.join([*map(str,c),'0']) for c in clauses)+'\n')
    for resultlimit,subsetlimit,reason,num in [(6,1024,'exhausted',6),(5,1024,'additional-core-found',5),(6,1,'subset-budget',0)]:
        out=root/f'case-{resultlimit}-{subsetlimit}'
        run('alternatives',src,'-o',out,'--max-results',resultlimit,'--max-subsets',subsetlimit)
        m=json.loads((out/'manifest.json').read_text());assert m['complete']==(reason=='exhausted') and m['stop_reason']==reason and len(m['cores'])==num
        built={tuple(e['ids']) for e in m['cores']}
        assert built<=cores and (built==cores)==m['complete']
        for e in m['cores']:
            path=out/e['certificate'];run('verify',src,path);r=json.loads(path.read_text())
            assert r['core']==e['ids']
            for witness in r['witnesses']:
                assert [i for i in r['core'] if not satisfies(clauses[i-1],witness['model'])]==[witness['removed']]
        print('examined:',m['examined_subsets'],'stop:',m['stop_reason'])
        if reason=='exhausted':
            f=out/m['cores'][0]['certificate'];c=json.loads(f.read_text());c['witnesses'][0]['removed']=10;f.write_text(json.dumps(c));run('verify',src,f,rc=2)
