"""Compare the public study and CSV CLIs at an exactly known 4/5 threshold."""
import csv
import io
import json
import subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
records=[]
for text,canonical,goal in [('0.8','0.8',2),('8E-1','0.8',2),('0.80000000000000001','0.80000000000000001',3),
                            ('0.79999999999999999','0.79999999999999999',2),('.8000','0.8',2)]:
    def invoke(cli):
        return subprocess.check_output(['node',str(ROOT/cli),str(ROOT/'examples/additive.csv'),'4',text],text=True)
    study=json.loads(invoke('cli.js'))
    csv_row=next(csv.DictReader(io.StringIO(invoke('sensitivity.js'))))
    assert study['curve'][1]['absolute']==0.8
    assert study['targetDecimal']==csv_row['target']==canonical
    assert study['crossings']['absolute']['k']==int(csv_row['Phi_min_panel'])==goal
    records.append(dict(input=text,targetDecimal=canonical,Phi_2=study['curve'][1]['absolute'],minimum_panel=goal))
print(json.dumps(records,indent=2))
