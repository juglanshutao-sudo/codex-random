import sys, json, itertools, collections
from pathlib import Path
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from model import Matrix,exact
from seriate import estimate
rows=[json.loads(s) for s in (root/'evidence/v1/study/trials.jsonl').read_text().splitlines()]
first=next(x for x in rows if x['delta']>0)
print("first baseline win per protocol",{k:first[k] for k in ('width','fn','fp','seed','delta','exact_distance','greedy_distance')})
print("published selection",json.loads((root/'evidence/v1/study/counterexample/scenario.json').read_text()))
# Independent exhaustive scorer using list of true column positions
for r in [rows[0],first,rows[54],rows[-1]]:
    m=Matrix(tuple(r['type_names']), dict(r['input']))
    def gaps(order):
        total=0
        for j in range(len(m.types)):
            p=[k for k,x in enumerate(order) if (m.rows[x] >> j) & 1]
            total+=max(p)-min(p)+1-len(p) if p else 0
        return total
    counts=collections.Counter(gaps(p) for p in itertools.permutations(m.rows))
    v,sols=exact(m)
    assert (v,2*len(sols))==(min(counts),counts[min(counts)])
    a,_=estimate(m,truth=r['truth'])
    b,_=estimate(m,truth=sorted(m.rows))
    assert a['representative']==b['representative'] and a['baseline']==b['baseline']
    print('direct exhaustive oracle',r['seed'],r['width'],r['fn'],r['fp'],v,len(sols))
