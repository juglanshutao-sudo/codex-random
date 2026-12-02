"""Offline V1 regression checks; run from project root."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET
from plate import decode
from geometry import classify

def run(source, dest, *options):
    return subprocess.run([sys.executable,'plate.py',str(source),'--out',str(dest),*options],
                          capture_output=True,text=True)

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    result = run('examples/numpad.json', d)
    assert result.returncode == 0, result.stderr
    print(result.stdout.strip())
    with (d/'coordinates.csv').open() as f:
        records = list(csv.DictReader(f))
    assert len(records)==17
    for i,x,y in [(0,9.525,9.525),(7,66.675,38.1),(15,19.05,85.725)]:
        assert (float(records[i]['x_mm']),float(records[i]['y_mm']))==(x,y)
    svg=ET.parse(d/'plate.svg').getroot()
    assert svg.get('width').endswith('mm')
    assert len(svg.findall('.//{*}polygon')) == 17
    assert svg.get('viewBox').split()[2] == svg.get('width')[:-2]
    stable = {p:p.read_bytes() for p in d.iterdir() if p.is_file()}
    assert run('examples/numpad.json',d).returncode == 0
    assert all(p.read_bytes()==v for p,v in stable.items())
    for prop,value in [('w2',2),('l',True),('d',True),('w',0)]:
        bad = d/'bad.json'
        bad.write_text(json.dumps([[{prop:value},'A']]))
        res = run(bad,d)
        assert res.returncode==2 and f'$[0][0].{prop}' in res.stderr
        assert all(p.read_bytes()==v for p,v in stable.items())
    result=run('examples/conflict.json',d)
    assert result.returncode==1
    event=json.loads((d/'report.json').read_text())['contacts']
    assert [e['relation'] for e in event]==['overlap']
    print(result.stdout.strip(),event)
    wide = d/'wide.json'
    wide.write_text(json.dumps([['A']*22]))
    result=run(wide,d)
    assert result.returncode==0
    assert json.loads((d/'report.json').read_text())['page_grid_columns_rows']==[3,1]
    print(result.stdout.strip())
base=[[{'rx':2,'ry':3,'w':2},'A','B'],['C']]
normal=decode(base,19.05,12,15)
base[0][0]['r']=90
turned=decode(base,19.05,12,15)
for i,a in enumerate(normal):
    b=turned[i]
    assert math.isclose(b.x, 2*19.05-(a.y-3*19.05),abs_tol=1e-9)
    assert math.isclose(b.y, 3*19.05+(a.x-2*19.05),abs_tol=1e-9)
    assert math.isclose(math.dist(*b.corners[:2]),12)
    for j in range(i):
        assert math.isclose(math.dist((a.x,a.y),(normal[j].x,normal[j].y)),
                            math.dist((b.x,b.y),(turned[j].x,turned[j].y)))
print('90-degree invariance (all pairs), rectangle dimensions, row reset, rejects, deterministic re-export: OK')
