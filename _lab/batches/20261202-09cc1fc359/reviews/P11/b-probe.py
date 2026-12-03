"""Check cubic Routh counts from raw data and exercise a repeated open-axis pole."""
import csv
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from nyquist import Loop,estimate

base=Path('evidence/v1')
rows=list(csv.DictReader((base/'trials.csv').open()))
counts=Counter()
for row in rows:
    a,b,c,d=json.loads(row['denominator'])
    gain=float(row['gain'])
    first_col=[a,b,(b*c-a*(d+gain))/b,d+gain]
    truth=sum(x*y<0 for x,y in zip(first_col,first_col[1:]))
    assert truth==int(row['reference_z'])
    assert row['budget']==row['evaluations']
    accurate=(row['status'] in ('stable','unstable') and int(row['z_est'])==truth)
    assert accurate==(row['outcome']=='correct')
    if float(row['zeta'])<=.01 and float(row['ratio'])>1 and row['budget']=='48':
        counts[row['method'],row['outcome']]+=1
print('independent Routh sign counts and real sample budgets:',len(rows),'primary counts:',counts)
for name in ['trials.csv','cells.csv','outcomes.svg','summary.json']:
    assert (base/name).read_bytes()==(Path('independent-rerun')/name).read_bytes()
print('all four study artifacts replayed byte-identically')
spec={'numerator':[1],'denominator':[1,0,3,0,3,0,1],'gains':[1],'omega_min':.031,'radius':30,'budget':48}
loop=Loop.build(spec['numerator'],spec['denominator'])
for method in ('fixed','adaptive'):
    try:
        r,_=estimate(loop,1,.031,30,48,method)
        print('triple open-axis poles ±j; method/status/evaluations:',method,r['status'],r['evaluations'])
    except Exception as error:
        print('triple open-axis poles ±j;',method,type(error).__name__,str(error))
with tempfile.TemporaryDirectory() as out:
    here=Path(out); path=here/'case.json'; path.write_text(json.dumps(spec))
    result=subprocess.run([sys.executable,'-B','run.py',str(path),'--out',str(here/'result')],text=True,capture_output=True)
    print('CLI exit:',result.returncode,'summary exists:',(here/'result/summary.csv').exists())
    print((result.stderr or result.stdout).strip())
