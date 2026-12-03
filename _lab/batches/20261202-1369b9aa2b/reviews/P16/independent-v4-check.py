"""Run from an isolated project archive; code 1 means disagreement with the SVG oracle."""
from fractions import Fraction as F
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

project=Path.cwd()
def draw(data, budget=4096):
    with TemporaryDirectory() as tmp:
        dest=Path(tmp)
        src,receipt,proof,svg = [dest/name for name in ('s','r','p','v')]
        src.write_text(json.dumps(data))
        subprocess.run([sys.executable,'-B',str(project/'cord.py'),src,'--budget',str(budget),
                        '--json',receipt,'--proof',proof,'--svg',svg],check=True,capture_output=True)
        shutil.copy2(project/'audit.py',dest/'audit.py')
        result=subprocess.run([sys.executable,'-I','-S','audit.py','s','r','p'],cwd=dest,check=True,capture_output=True)
        assert json.loads(result.stdout)['verified'] is True
        dom=ET.parse(svg)
        marks=[[F(z.get(k)) for k in ('cx','cy')] for z in dom.findall('{*}circle')]
        boxes=[[F(z.get(k)) for k in ('x','y','width','height')] for z in dom.findall('{*}rect')]
        return json.loads(receipt.read_bytes()),marks,boxes

for scale in (F(1,10**28),F(1),F(10**28)):
    for axis in range(2):
        for direction in (-1,1):
            start=[0,0]
            end=start[:]
            end[axis]=str(8*direction*scale)
            data=dict(unit='u',segments=[[start,start,start,end]],stations=[0,str(scale),str(8*scale),str(9*scale)],
                      tolerance=str(scale/256))
            receipt,marks,boxes=draw(data)
            coords=[]
            for t in [F(0),F(1,8),F(1)]:
                pt=[F(35),F(60)]
                pt[axis]+=(620,410)[axis]*(t if direction>0 else 1-t)
                coords.append(pt)
            assert marks==coords and boxes==[]
            assert receipt['stations'][1]['parameters']==[{'segment':1,'t':['1/2','1/2']}]
            print('axis','xy'[axis],'sign',direction,'k',scale,'markers',[[float(k) for k in m] for m in marks])
for point in [[0,0],['-7e80','8e90']]:
    data=dict(unit='u',segments=[[point]*4,[point]*4],stations=[0,1,0,-1],tolerance='1e-30')
    receipt,marks,boxes=draw(data,2)
    assert marks==[[345,265],[345,265]] and boxes==[]
    assert [s['status'] for s in receipt['stations']]==['certified','out_of_range','certified','out_of_range']
    assert receipt['stations'][0]['parameters']==[{'segment':1,'t':['0','1']},{'segment':2,'t':['0','1']}]
    print('two point segments',point,'center [345,265], full [0,1] x2 verified')
passed=True
for axis in (0,1):
    def xyz(a):
        return [a,0] if axis==0 else [0,a]
    data=dict(unit='m',segments=[[xyz(i+j) for j in range(4)] for i in (0,3)],
              stations=[4,3,6,0,4],tolerance='1/10')
    receipt,marks,boxes=draw(data,2)
    assert [s['status'] for s in receipt['stations']]==['coarse','certified','certified','certified','coarse']
    assert [F(s['witness']['point'][axis]) for s in receipt['stations']]==[3,3,6,0,3]
    origin=(35,60)[axis]
    extent=(620,410)[axis]
    expected=[origin+extent*F(t,6) for t in (3,3,6,0,3)]
    observed=[m[axis] for m in marks]
    expected_widths=[F(extent,2)]*2
    observed_widths=[b[axis+2] for b in boxes]
    equal=observed==expected and observed_widths==expected_widths
    print('mixed coarse/certified axis','xy'[axis],'matches',equal,
          'actual centers',list(map(float,observed)),'expected',list(map(float,expected)),
          'actual box spans',list(map(float,observed_widths)),'expected',list(map(float,expected_widths)))
    passed &= equal
sys.exit(0 if passed else 1)
