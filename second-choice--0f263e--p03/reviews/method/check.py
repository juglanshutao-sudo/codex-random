"""Conditional support and paired equal-information comparison, plus a public fit audit."""
from collections import Counter
import csv
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
def table(stem):
    return list(csv.DictReader((project/f'evidence/{stem}.csv').open()))
rows, estimates, logs = (table(k) for k in ('replicates','estimates','logs'))
paired={}
for reg in ('A_to_B','B_to_A','confounded','rare_B_only'):
    cost = {(r['method'],r['rep']):float(r['cost']) for r in rows if r['regime']==reg}
    delta=[cost['both_no_switch',rep]-v for (method,rep),v in cost.items() if method=='exposure']
    paired[reg] = dict(n=len(delta),mean=statistics.mean(delta), positive=sum(x>0 for x in delta))
rare=[r for r in estimates if r['regime']=='rare_B_only' and r['A_to_B']]
slots=Counter(int(r['slots']) for r in logs if r['regime']=='rare_B_only' and r['state']=='B')
counter=[]
with tempfile.TemporaryDirectory() as tmp:
    for bought in (0,1):
        p=Path(tmp)/f'sales{bought}.csv'
        p.write_text('state,slots,sold_A,sold_B\nAB,100,49,29\nA,100,50,0\nB,1,0,'+str(bought)+'\n')
        output=subprocess.check_output([sys.executable,'-B','study.py','fit',str(p)],cwd=project,text=True)
        r=json.loads(output)
        counter.append(dict(last_sale=bought,order=r['order'], identified=r['identified'],
                            raw=r['raw'][0],clipped=r['switch'][0],issues=r['issues']))
print(json.dumps(dict(paired_vs_both_no_switch=paired,rare_B_only_slots_frequency=slots,
    rare_estimable=len(rare),rare_A_to_B_boundary=sum(float(r['A_to_B']) in (0.,1.) for r in rare),
    single_slot_audit=counter),indent=2))
