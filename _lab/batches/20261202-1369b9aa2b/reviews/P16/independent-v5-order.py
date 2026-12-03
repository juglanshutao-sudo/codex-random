"""Order invariance on a translated, descending-x, 3–4–5 diagonal."""
from fractions import Fraction as F
from itertools import permutations
from pathlib import Path
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

root=Path.cwd()
def source_point(step):
    return [125-3*step,-750+4*step]

def paper(step):
    # 18 by 24 model units fitting in 620 by 410 screen units (height binds).
    return (35+(18-3*step)*F(410,24),60+4*step*F(410,24))

def box(left,right):
    a,b=paper(left),paper(right)
    return (b[0],a[1],a[0]-b[0],b[1]-a[1])

observed={}
with TemporaryDirectory() as temp:
    d=Path(temp)
    shutil.copy2(root/'audit.py',d/'audit.py')
    for order in permutations([5,15,20,30]):
        targets=[order[0],-1,*order[1:],20,0,5,15,31]
        data=dict(unit='u',tolerance='1/10',stations=targets,
                  segments=[[source_point(i+j) for j in range(4)] for i in (0,3)])
        (d/'s').write_text(json.dumps(data))
        subprocess.run([sys.executable,'-B',str(root/'cord.py'),'s','--budget','2','--json','r',
                        '--proof','p','--svg','v'],cwd=d,capture_output=True,check=True)
        audit=subprocess.run([sys.executable,'-I','-S','audit.py','s','r','p'],cwd=d,capture_output=True,check=True)
        assert json.loads(audit.stdout)==dict(verified=True,leaves=2,stations=len(targets))
        dom=ET.parse(d/'v')
        report=json.loads((d/'r').read_text())
        coords=[tuple(F(el.get(k)) for k in ('cx','cy')) for el in dom.findall('{*}circle')]
        boxes=[tuple(F(el.get(k)) for k in ('x','y','width','height')) for el in dom.findall('{*}rect')]
        expected_coords=[]
        expected_boxes=[]
        for dist,row in zip(targets,report['stations'],strict=True):
            assert F(row['distance'])==dist
            if dist in observed:assert observed[dist]==row
            observed[dist]=row
            if dist in (-1,31):
                assert row['status']=='out_of_range'
                continue
            step={0:0,5:0,15:3,20:3,30:6}[dist]
            assert list(map(F,row['witness']['point']))==source_point(step)
            expected_coords.append(paper(step))
            if dist in (5,20):
                assert row['status']=='coarse'
                expected_boxes.append(box(step,step+3))
            else:
                assert row['status']=='certified'
        assert coords==expected_coords and boxes==expected_boxes,(targets,coords,boxes)
    print('24 orderings x 10 rows; 192 circles + 96 coarse boxes matched exact screen geometry.')
    print('Independent audit for all 24 receipts; per-distance receipt rows matched across orderings.')
    print('Witness centers start/middle/end:',[tuple(map(float,paper(k))) for k in (0,3,6)])
    print('Coarse boxes first/second:',[tuple(map(float,box(k,k+3))) for k in (0,3)])
