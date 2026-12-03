"""Independent checks for V1; run from any working directory."""
import csv
import json
import subprocess
import sys
import tempfile
from decimal import Decimal as D
from pathlib import Path

project = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    def call(source, tag, *options):
        folder = root / tag
        proc = subprocess.run([sys.executable, str(project/'baseflow.py'), str(source),
                               str(folder), *options], text=True, capture_output=True)
        print(tag, proc.returncode, (proc.stderr.strip() or proc.stdout.strip()).replace(temp, 'TMP'))
        return proc.returncode, folder
    def rows(file):
        with file.open(newline='') as stream:
            return list(csv.DictReader(stream))
    def source(values):
        file = root/'source.csv'
        with file.open('w', newline='') as stream:
            w = csv.writer(stream)
            w.writerow(['monitoring_location_id','time','parameter_code','statistic_id','unit_of_measure','value'])
            for day,value in enumerate(values,1):
                w.writerow(['review','2024-02-%02d'%day,'00060','00003','ft^3/s',value])
        return file
    code, real = call(project/'examples/difficult-run.csv','water')
    daily = rows(real/'daily.csv')
    peak = max(daily, key=lambda x:D(x['total']))
    print('Highest flow, total, base, quick and bracketing turns:',*[peak[k] for k in ('time','total','base','quick','left_turn','right_turn')])
    assert all(D(x['base'])+D(x['quick'])==D(x['total']) for x in daily if x['base'])
    for f in real.iterdir():
        assert f.read_bytes()==(project/'examples'/'water-year-2002'/f.name).read_bytes()
    code, mixed = call(source([8,2,6,4,10,'',9,3,11]),'mixed','--block-days','1')
    md = rows(mixed/'daily.csv')
    assert [x['base'] for x in md[:6]]==['','2','3','4','','']
    lone = next(x for x in rows(mixed/'blocks.csv') if x['minimum_day']=='2024-02-08')
    print('Isolated minimum:', lone['decision'], md[7]['status'], repr(md[7]['base']))
    print('Summary turns versus daily flags:', json.loads((mixed/'summary.json').read_text())['turning_blocks'], sum(x['status']=='turn' for x in md))
    code, bad = call(source([2,'NaN']),'nonfinite')
    assert code==2 and not bad.exists()
