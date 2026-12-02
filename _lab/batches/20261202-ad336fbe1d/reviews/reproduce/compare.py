"""Compare untimed fields from author's archive and a clean reproduction."""
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
for num in range(1,5):
    slot=f'p{num:02}'
    project=next(root.glob('*--ad33--'+slot))
    pairs={
        1:[('v0.json','replay-v0.json'),('demo.json','replay-demo.json'),('exhaustive.csv','replay/exhaustive.csv'),('timings.csv','replay/timings.csv')],
        2:[('v0.json','replay-v0.json'),('layers.csv','replay/layers.csv'),('study.json','replay/study.json'),('demo.txt','replay-demo.txt')],
        3:[('v0.json','replay-v0.json'),('trap.json','replay-demo.json'),('validation.json','replay-validation.json'),('timings.csv','replay-timings.csv')],
        4:[('v0.json','replay-v0.json'),('study/raw.csv.gz','replay/raw.csv.gz'),('study/scale.csv','replay/scale.csv')],
    }[num]
    for a,b in pairs:
        left,right=project/'evidence'/a,project/b
        if '.csv' in a:
            def read_table(path):
                opener=gzip.open if path.suffix=='.gz' else open
                with opener(path,'rt',newline='') as f:
                    return [{k:v for k,v in row.items() if not k.endswith('_ns')} for row in csv.DictReader(f)]
            x,y=read_table(left),read_table(right)
            print(slot,a,len(x),len(y),'non-timing rows equal',x==y)
        else:
            def read(path):
                s=path.read_text()
                return json.loads(s) if path.suffix=='.json' else s
            x,y=read(left),read(right)
            print(slot,a,'content equal',x==y)
    print(slot,'study replay bytes',[(str(p.relative_to(project)),p.stat().st_size) for p in sorted(project.glob('replay/*'))])
