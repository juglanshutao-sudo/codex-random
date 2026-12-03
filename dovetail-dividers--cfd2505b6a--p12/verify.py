"""Exercise the public CLI, then recover actual dimensions from its PDF/SVG."""
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import fitz

sys.dont_write_bytecode = True
from geometry import Stock, assess, candidates, layout

ROOT = Path(__file__).resolve().parent
MM = 25.4/72
SG = "{http://www.w3.org/2000/svg}"


def cli(*args, code=0):
    out = subprocess.run([sys.executable,'dovetail.py',*map(str,args)],cwd=ROOT,
                         env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True)
    assert out.returncode == code,(out.stdout,out.stderr)
    return (out.stdout+out.stderr).strip()


def pdf_shapes(page):
    polygons, lines = [],[]
    for obj in page.get_drawings():
        if obj['type']=='f':
            points=[]
            for it in obj['items']:
                if it[0]=='l':
                    points.extend([it[1],it[2]])
                elif it[0]=='re':
                    rect=it[1]
                    points.extend([rect.top_left,rect.top_right,rect.bottom_right,rect.bottom_left])
            coords=list(dict.fromkeys((p.x*MM,p.y*MM) for p in points))
            polygons.append(coords)
        elif obj['type']=='s':
            for it in obj['items']:
                if it[0]=='l':
                    lines.append(tuple(a*MM for a in [it[1].x,it[1].y,it[2].x,it[2].y]))
    return polygons,lines


def intersect(poly, y):
    result=[]
    for (xa,ya),(xb,yb) in zip(poly,poly[1:]+poly[:1]):
        if min(ya,yb)<y<max(ya,yb):
            result.append(xa+(y-ya)*(xb-xa)/(yb-ya))
    return (min(result),max(result)) if result else None


def audit_partition(tails,pins,w,t,d):
    origin=(297-w)/2
    tail_top=106-(2*d+t)/2
    pin_top=106-(2*t+d)/2
    worst=0.
    for i in range(65):
        u=(i+0.5)/65
        for ty in (tail_top+(1-u)*d,tail_top+d+t+u*d):
            py=pin_top+t+u*d
            iv=[(a-origin,b-origin) for poly in tails if (v:=intersect(poly,ty)) for a,b in [v]]
            iv += [(w-(b-origin),w-(a-origin)) for poly in pins if (v:=intersect(poly,py)) for a,b in [v]]
            iv.sort()
            assert len(iv)==9
            errors=[abs(iv[0][0]),abs(iv[-1][1]-w)]
            errors.extend(abs(b-a) for (_,b),(a,_) in zip(iv,iv[1:]))
            worst=max(worst,*errors)
    assert worst < .001,worst
    return worst


def exists_line(lines,expected,tol=.0003):
    return any(max(abs(a-b) for a,b in zip(line,expected))<tol for line in lines)


def audit_files(folder):
    w,t,d=120,12,18
    with fitz.open(folder/'pair.pdf') as doc:
        assert len(doc)==3
        shapes=[pdf_shapes(p) for p in doc]
        for p,(_,lines) in zip(doc,shapes):
            assert abs(p.rect.width*MM-297)<.001 and abs(p.rect.height*MM-210)<.001
            assert exists_line(lines,(118,196,168,196)) and exists_line(lines,(118,186,118,196))
        pdf_err=audit_partition(shapes[0][0],shapes[1][0],w,t,d)
        for idx,face,end in [(0,d,t),(1,t,d)]:
            y=106-(2*face+end)/2
            for h in [y,y+face,y+face+end,y+2*face+end]:
                assert exists_line(shapes[idx][1],(88.5,h,208.5,h))
        walks=[]
        for y,x0,step in [(104,7,306/11),(115,111,-306/11)]:
            marks=sorted([a-88.5 for a,b,c,e in shapes[2][1]
                          if abs(b-y+2)<.001 and abs(e-y-2)<.001 and abs(a-c)<.001],
                         reverse=step<0)
            assert len(marks)==4
            assert max(abs(v-x0-j*step) for j,v in enumerate(marks))<.001
            walks.append([round(v,5) for v in marks])
    svgs=[]
    for path in sorted(folder.glob('*.svg')):
        root=ET.parse(path).getroot()
        assert (root.get('width'),root.get('height'))==('297mm','210mm')
        svgs.append([[tuple(map(float,v.split(','))) for v in el.get('points').split()] for el in root.findall(SG+'polygon')])
    return dict(pdf_max_interface_error_mm=round(pdf_err,9),
                svg_max_interface_error_mm=audit_partition(*svgs[:2],w,t,d),
                width_mm=w,pdf_calibration_xy_mm=[50,10],pdf_walks_from_A_mm=walks,
                sampled_sections_each_format=130)


def audit_inputs():
    rng=random.Random(29)
    checked=0
    for _ in range(350):
        stock=Stock.load(dict(width=rng.uniform(20,250),tail_thickness=rng.uniform(2,32),
                    pin_thickness=rng.uniform(2,32),edge_a=rng.uniform(2,20),edge_b=rng.uniform(2,20),
                    chisel=rng.uniform(.5,12),angle_deg=rng.uniform(1,25),root_ratio=rng.uniform(.35,6)))
        rows=list(candidates(stock))
        assert rows[-1]['issues'] and all(assess(stock,rows[-1]['count']+j)['issues'] for j in range(1,8))
        for row in rows[:-1]:
            job=layout(stock,row)
            for section in [job['root'],job['tip']]:
                spans=[b-a for a,b in zip(section,section[1:])]
                assert min(spans)>stock.chisel-1e-8
                assert abs(sum(spans)-stock.width)<1e-8
            assert abs(job['step_last_a']-(stock.width-stock.edge_b)-(row['pin_outer'] or 0))<1e-8
            checked+=1
    return checked


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'result'
        text=cli('examples/drawer.json','--tails',4,'--out',out)
        result=audit_files(out)
        for filename in out.iterdir():
            assert filename.read_bytes()==(ROOT/'demo'/filename.name).read_bytes(),filename.name
        no=cli('examples/too-narrow.json',code=1)
        assert '1.348' in no
        denied=Path(tmp)/'denied'
        fail=cli('examples/drawer.json','--tails',5,'--out',denied,code=2)
        assert '5.286' in fail and not denied.exists()
        single=Path(tmp)/'single'
        cli('examples/single.json','--tails',1,'--out',single)
        one=json.loads((single/'layout.json').read_text())
        assert one['selected']['pin_outer'] is None and one['from_a']==[6.]
        malformed=Path(tmp)/'bad.json'
        malformed.write_text('{"width": false}')
        cli(malformed,code=2)
        result.update(stocks_tested=350,valid_layouts_checked=audit_inputs(),
                      rejected_five_tails_mm=5.286,single_tail=True,
                      no_solution_root_mm=1.348,identical_demo_files=5,
                      export_command=text.splitlines()[-1].split('  ·  ')[0],
                      demo_pdf_sha256=hashlib.sha256((out/'pair.pdf').read_bytes()).hexdigest())
        print(json.dumps(result,ensure_ascii=False,indent=2))
