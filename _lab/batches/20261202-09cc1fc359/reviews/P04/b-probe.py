"""Untimed exhaustive-cut oracle and tie-orientation counterexample through the CLI."""
import csv
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path

raw=list(csv.DictReader(open('evidence/raw.csv')))
replay=list(csv.DictReader(open('independent-rerun.csv')))
cols=[k for k in raw[0] if k not in ('warm_ns','cold_ns','initial_ns')]
assert len(raw)==len(replay)==3072
assert all(a[k]==b[k] for a,b in zip(raw,replay) for k in cols)
print('row alignment and deterministic fields equal:',len(raw),cols)
case={'n':5,'edges':[[i,i+1,2] for i in range(3)],'update':[0,1,3], 'queries':[[0,3],[3,0],[0,4],[4,0],[1,2]]}
with tempfile.TemporaryDirectory() as out:
    path=Path(out)/'cut.json'
    for before,after in ((2,3),(2,0),(2,2),(2**128+7,2**128+8)):
        for e in case['edges']:e[2]=before
        case['update'][2]=after
        path.write_text(json.dumps(case))
        optimal=[]
        for s,t in case['queries']:
            opt=min(sum((after if e[:2]==[0,1] else e[2]) for e in case['edges'] if bool(mask>>e[0]&1)!=bool(mask>>e[1]&1))
                    for mask in range(1,32) if mask>>s&1 and not mask>>t&1)
            optimal.append(opt)
        for name in ['direct','rebuild','single','all']:
            proc=subprocess.run([sys.executable,'-B','cli.py',str(path),'--audit','--method',name],capture_output=True,text=True,check=True)
            result=json.loads(proc.stdout)
            answers=result['answers']
            assert [a['value'] for a in answers]==optimal
            if after==3 and name in ('single','all'):
                print('direction probe',name,[(a['value'],a['source']) for a in answers[:2]])
        print('four CLI methods agree, edge before/after:',before,after,'independent values:',optimal)
