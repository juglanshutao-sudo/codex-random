"""Replay both exported target fields through both public CLIs."""
import csv
import io
import json
import subprocess
from decimal import Decimal
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def exported(text):
    def run(tool):
        return subprocess.check_output(['node',str(root/tool),str(root/'examples/additive.csv'),'4',text],text=True)
    study = json.loads(run('cli.js'))
    rows = list(csv.DictReader(io.StringIO(run('sensitivity.js'))))
    assert all(row['target'] == study['targetDecimal'] for row in rows)
    absolute = study['crossings']['absolute']
    assert rows[0]['Phi_status'] == absolute['status']
    assert rows[0]['Phi_min_panel'] == ('' if absolute['k'] is None else str(absolute['k']))
    return study['targetDecimal'], rows[0]['target'], study['crossings'], rows


cases=['1e-254','1e-255','1e-400','10e-400','1.00E-399','0.1e-399','+1.0e-400',
       '.'+'0'*249+'1e-400','.'+'9'*255,'0.'+'9'*254,'0.80000000000000001']
assert max(map(len,cases)) == 256
records=[]
for text in cases:
    json_target, csv_target, decisions, rows = exported(text)
    assert Decimal(text) == Decimal(json_target) == Decimal(csv_target)
    assert len(json_target) <= 256
    for recovered in {json_target,csv_target}:
        assert exported(recovered) == (json_target,csv_target,decisions,rows)
    records.append(dict(input=text,exported=json_target,length=len(json_target),same_decisions=True))
print(json.dumps(records,indent=2))
