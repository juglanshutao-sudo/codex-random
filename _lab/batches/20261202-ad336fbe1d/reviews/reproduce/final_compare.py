"""Compare clean replay with the final commit's specified evidence files."""
import csv
import gzip
import json
import sys
from pathlib import Path

root=Path(sys.argv[1])
projects={
'p01': [('evidence/v0.json','replay-v0.json'),('evidence/demo.json','replay-demo.json'),
        ('evidence/sensitivity.json','replay-sensitivity.json'),('evidence/exhaustive.csv','replay/exhaustive.csv'),('evidence/timings.csv','replay/timings.csv')],
'p02': [('evidence/v0.json','replay-v0.json'),('evidence/demo.txt','replay-demo.txt'),('evidence/boundary-after.json','replay-boundary.json'),
        *[('evidence/'+s,'replay/'+s) for s in ['layers.csv','phase-layers.csv','study.json','phase-summary.json']]],
'p03': [('evidence/v0.json','replay-v0.json'),('evidence/trap.json','replay-demo.json'),('evidence/v3-validation.json','replay-validation.json'),
        ('evidence/timings.csv','replay-timings.csv'),('evidence/v3-pruning.csv','replay-pruning.csv'),('evidence/v3-unique-trap.json','replay-greedy.json')],
'p04': [('evidence/v0.json','replay-v0.json'),('examples/multigraph.cert.json','replay-cert.json'),
        ('evidence/study/raw.csv.gz','replay/raw.csv.gz'),('evidence/study/scale.csv','replay/scale.csv'),
        ('evidence/edge-order/graphs.jsonl','replay-order/graphs.jsonl'),('evidence/edge-order/trials.csv','replay-order/trials.csv')]
}
def read(p):
    if '.csv' in p.name:
        op=gzip.open if p.suffix=='.gz' else open
        with op(p,'rt',newline='') as f:
            return [{k:v for k,v in row.items() if not k.endswith('_ns')} for row in csv.DictReader(f)]
    if p.suffix=='.json':
        return json.loads(p.read_text())
    return p.read_bytes()
for slot,pairs in projects.items():
    folder=next(root.glob('*--'+slot))
    for a,b in pairs:
        x=read(folder/a);y=read(folder/b)
        print(slot,a,b,'rows' if isinstance(x,list) else 'content',len(x) if isinstance(x,list) else '', 'match',x==y)
        assert x==y
