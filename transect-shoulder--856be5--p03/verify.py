"""Verify bundled artifacts and exercise public CLI, including error paths."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from model import Survey, fit, simulate

root = Path(__file__).resolve().parent


def cli(*args):
    return subprocess.run([sys.executable,str(root/'transect.py'),*map(str,args)],
                          capture_output=True,text=True)


cells = list(csv.DictReader((root/'demo/study/summary.csv').open()))
assert len(cells)==8 and max(abs(float(cell['count_z'])) for cell in cells)<5
rows = list(csv.DictReader((root/'demo/study/replicates.csv').open()))
assert len(rows)==3200
for row in rows[::37]:
    s = Survey(length=float(row['length_km']),sigma=float(row['sigma_true_m']),g0=float(row['g0']))
    _, y, _, hit = simulate(s,int(row['seed']))
    replay = fit(abs(y[hit]),s.length,s.width)
    assert len(y)==int(row['population']) and replay['n']==int(row['n'])
    assert abs(replay['corrected_per_km2']-float(row['corrected_per_km2']))<1e-9
ll = [float(r['loglik']) for r in csv.DictReader((root/'demo/study/ridge.csv').open())]
assert max(ll)-min(ll)<1e-10
refit = cli('fit',root/'demo/survey/detections.csv','--length-km',80,'--width-m',100)
assert refit.returncode==0 and json.loads(refit.stdout)==json.loads((root/'demo/survey/survey.json').read_text())['fit']
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp)/'input.csv'
    for content,code in [('distance_m\n',0),('distance_m\n-3\n',2),('other\n3\n',2)]:
        path.write_text(content)
        proc = cli('fit',path,'--length-km',4,'--width-m',100)
        print(f"{content!r} -> exit {proc.returncode}, {proc.stderr.strip() or 'empty survey accepted'}")
        assert proc.returncode==code
print('8 count checks, 87 replayed replicates, 5 equivalent likelihoods, independent CSV refit: OK')
