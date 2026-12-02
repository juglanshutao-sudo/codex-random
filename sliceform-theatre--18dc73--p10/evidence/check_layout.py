"""Read the independent PDF vectors, text boxes and scale, including the placement page."""
import json
from math import dist, hypot
from pathlib import Path
import re
import sys
import subprocess
import tempfile
from xml.etree import ElementTree as ET
import fitz

ROOT = Path(__file__).resolve().parents[1]
MM = 25.4/72
NS = {"s":"http://www.w3.org/2000/svg"}

def gap(a, b, p):
    dx, dy = b[0]-a[0], b[1]-a[1]
    along = ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy) if (dx or dy) else 0
    t = max(0,min(1,along))
    return hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)

def signed(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])

def separation(a,b,c,d):
    if signed(a,b,c)*signed(a,b,d)<0 and signed(c,d,a)*signed(c,d,b)<0:
        return 0
    return min(gap(a,b,c),gap(a,b,d),gap(c,d,a),gap(c,d,b))

def inspect(folder):
    model = json.loads((folder/'model.json').read_text())
    pitch = model['settings']['spacing']
    aa = model['fixed']
    checking = []
    with fitz.open(folder/'templates.pdf') as doc:
        guide = doc[0]
        assert 'placement' in guide.get_text().lower(), 'missing A placement guide'
        lines = [d['items'][0] for d in guide.get_drawings() if len(d['items']) == 1]
        stations = [line for line in lines if line[0]=='l' and abs(line[1].y-line[2].y)<.01 and abs((line[1].x+line[2].x)*MM/2-105)<.02 and abs(line[2].x-line[1].x)*MM>15 and 75<line[1].y*MM<225]
        stations.sort(key=lambda s:-s[1].y)
        assert len(stations) == len(aa)
        for near, far in zip(stations,stations[1:]):
            assert abs((near[1].y-far[1].y)*MM-pitch) < .015
        guide_root=ET.parse(folder/'placement.svg').getroot()
        for name,line in zip(aa,stations):
            tag=guide_root.find(f's:line[@id="station-{name}"]',NS)
            assert abs(float(tag.get('y1'))-line[1].y*MM)<.015
            assert abs(float(tag.get('x1'))-line[1].x*MM)<.015
            assert abs(float(tag.get('x2'))-line[2].x*MM)<.015
            words=[w for w in guide.get_text('words') if w[4]==name]
            assert any(0 < line[1].y*MM-w[3]*MM < pitch for w in words), name
        for i, svg in enumerate(sorted(folder.glob('cut-*.svg')),1):
            page=doc[i]
            words=page.get_text('words')
            parts=ET.parse(svg).getroot()
            for mark in parts.findall('s:line[@class="witness"]',NS):
                name=mark.get('data-plate')
                (x1,y1,x2,y2) = [float(mark.get(k)) for k in ('x1','y1','x2','y2')]
                label=parts.find(f's:text[@id="retained-{name}"]',NS)
                cx=float(label.get('x'))
                best=min((w for w in words if w[4]==name),key=lambda w:dist(((w[0]+w[2])*MM/2,w[3]*MM),(cx,float(label.get('y')))))
                rect=[(best[0]*MM,best[1]*MM),(best[2]*MM,best[1]*MM),(best[2]*MM,best[3]*MM),(best[0]*MM,best[3]*MM)]
                actual=[d['items'][0] for d in page.get_drawings() if len(d['items'])==1 and d['items'][0][0]=='l']
                assert any(dist((l[1].x*MM,l[1].y*MM),(x1,y1))<.015 and dist((l[2].x*MM,l[2].y*MM),(x2,y2))<.015 for l in actual)
                data=parts.find(f's:path[@id="{name}"]',NS).get('d')
                pts=[tuple(map(float,v.split(','))) for v in re.findall(r'[-\d.]+,[-\d.]+',data)]
                sides=list(zip(rect,rect[1:]+rect[:1]))
                edges=list(zip(pts,pts[1:]+pts[:1]))
                mark_gap=min(separation((x1,y1),(x2,y2),a,b) for a,b in sides)
                edge_gap=min(separation((x1,y1),(x2,y2),a,b) for a,b in edges)
                label_gap=min(separation(a,b,c,d) for a,b in sides for c,d in edges)
                assert min(mark_gap,edge_gap,label_gap) >= .38, (name,mark_gap,edge_gap,label_gap)
                checking.append((name,mark_gap,edge_gap,label_gap))
        assert len(checking)==len(aa)
    print(f'{folder.name}: {len(aa)} labelled A stations, {pitch:g} mm PDF pitch; minimum ID/mark {min(t[1] for t in checking):.3f} mm, mark/cut {min(t[2] for t in checking):.3f} mm, ID/cut {min(t[3] for t in checking):.3f} mm')
    return checking

if __name__ == '__main__':
    if sys.argv[1:]:
        for value in sys.argv[1:]:
            inspect(Path(value))
    else:
        for folder in sorted((ROOT/'examples').iterdir()):
            inspect(folder)
        with tempfile.TemporaryDirectory() as tmp:
            variant = Path(tmp)/'pear-13mm'
            subprocess.run([sys.executable,str(ROOT/'theatre.py'),'pear',str(variant),'--width','108',
                            '--spacing','13','--aspect','0.8','--thickness','0.55','--pdf'],check=True)
            inspect(variant)
            with fitz.open(variant/'templates.pdf') as doc:
                doc[0].get_pixmap().save(ROOT/'evidence'/'pear-13mm-placement.png')
                assert all(min(page.get_pixmap().samples)<90 for page in doc)
            sys.path.insert(0,str(ROOT))
            from verify import check_edition
            check_edition(variant)
