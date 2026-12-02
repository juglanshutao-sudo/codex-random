import json, subprocess, shutil, gzip, csv
from pathlib import Path
from collections import Counter
for field,new in [('stages',[]),('Webster_round_winners',['C']*5),('Webster_priorities_at_h',['bogus']*3)]:
    d=Path('..')/('altered-'+field);shutil.copytree('../run',d);p=d/'first.json'
    j=json.loads(p.read_text());j['strict'][field]=new;p.write_text(json.dumps(j))
    cmd=subprocess.run(['python','-B','verify.py',str(d)],text=True,capture_output=True)
    assert cmd.returncode and field in cmd.stderr
    print(field,cmd.returncode,cmd.stderr.splitlines()[-1])
with gzip.open('../v3/orders.csv.gz','rt') as f:
    counts=Counter(sum(bool(r[k]) for k in ('ABC','ACB','BAC','BCA','CAB','CBA')) for r in csv.DictReader(f))
assert dict(sorted(counts.items()))=={0:95811,1:110,2:528,3:1089,6:2170}
print('number of choices that lose a seat, recomputed frequency histogram',sorted(counts.items()))
