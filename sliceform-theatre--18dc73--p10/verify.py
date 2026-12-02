"""Check shipped contours and exercise digital failure cases; optional PDF check."""
import csv
import json
import re
from math import isclose, sqrt
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image
from geometry import Plate, band_range, build, polygon, sweep

ROOT = Path(__file__).resolve().parent
NS = {'s':'http://www.w3.org/2000/svg'}
EPS = .0002


def close(a,b):
    assert abs(a-b) < EPS, (a,b)


def check_edition(folder):
    report = json.loads((folder/'model.json').read_text())
    aa,bb,joints = build(report['shape'],**report['settings'])
    by_id = {p.id:p for p in aa+bb}
    if 'placement_guide' in report:
        guide=ET.parse(folder/report['placement_guide']).getroot()
        for fixed in aa:
            line=guide.find(f's:line[@id="station-{fixed.id}"]',NS)
            close(float(line.get('x1')),105-fixed.extent)
            close(float(line.get('x2')),105+fixed.extent)
            close(float(line.get('y1')),150-fixed.station)
            close(float(line.get('y2')),150-fixed.station)
    seen = set()
    svgs = sorted(folder.glob('cut-*.svg'))
    assert len(svgs)==report.get('cut_pages',report['paper_pages'])
    for sheet in svgs:
        root = ET.parse(sheet).getroot()
        assert (root.get('width'),root.get('height'),root.get('viewBox'))==('210mm','297mm','0 0 210 297')
        assert 'M 10 284 H 60' in root.find('s:path[@id="scale-50mm"]',NS).get('d')
        for path in root.findall('s:path[@id]',NS):
            ident = path.get('id')
            if ident=='scale-50mm':
                continue
            assert ident not in seen
            seen.add(ident)
            model = by_id[ident]
            points = [tuple(map(float,p.split(','))) for p in re.findall(r'[-\d.]+,[-\d.]+',path.get('d'))]
            assert len(points)==len(model.polygon) and path.get('d').endswith('Z')
            dx = points[0][0]-model.polygon[0][0]
            dy = points[0][1]+model.polygon[0][1]
            for (x,y),(u,z) in zip(points,model.polygon):
                assert 9.99<=x<=200.01 and 33.99<=y<=264.01
                close(x-dx,u)
                close(dy-y,z)
            # Replace in-memory model contours with inverse-transformed printed paths.
            model.polygon = [(x-dx,dy-y) for x,y in points]
    assert seen==set(by_id)
    assert not sweep(aa,bb,report['settings']['thickness'])
    with (folder/'joints.csv').open() as out:
        table = list(csv.DictReader(out))
    assert len(table)==len(joints)==report['slot_pairs']
    assert len({(r['A_fixed'],r['B_descends']) for r in table})==len(table)
    for r in table:
        for field,station_field,stop_field in [('A_fixed','x_mm','A_stop_mm'),('B_descends','y_mm','B_stop_mm')]:
            p = by_id[r[field]]
            loc,stop,wide = (float(r[t]) for t in [station_field,stop_field,'slot_width_mm'])
            for wall in [loc-wide/2,loc+wide/2]:
                assert any(abs(wall-x)<EPS and abs(stop-z)<EPS for x,z in p.polygon)
    for file in ('portrait.png','assembly.png'):
        with Image.open(folder/file) as art:
            art.verify()
    print(f'{folder.name}: {len(seen)} closed, in-bounds contours | {len(table)} joints matched to four printed corners each | {len(aa)*len(bb)} orthogonal sweeps clear')


def failure_controls():
    aa,bb,_ = build('pear')
    # Wipe a lower slot out of the actual section; the sweep must find this.
    b = bb[len(bb)//2]
    at = b.slots[len(b.slots)//2]
    b.polygon = [(u,z) for u,z in b.polygon if not (at[0]-EPS<=u<=at[1]+EPS and abs(z-at[2])<EPS)]
    hits = sweep(aa,[b],.38)
    assert hits
    print('removed moving slot: obstruction',hits)
    for options in [dict(spacing=2,thickness=1),dict(spacing=40),dict(width=float('nan')),dict(shape='ridge',spacing=13)]:
        options.setdefault('shape','pear')
        try:
            build(**options)
        except ValueError as exc:
            print('rejected:',str(exc))
        else:
            raise AssertionError(options)
    # Independent 40 x 30 mm ellipse half heights at x=0 and x=24.
    p=Plate('E','A',0,40)
    p.polygon=polygon(p,lambda x:(-30*sqrt(max(0,1-(x/40)**2)),30*sqrt(max(0,1-(x/40)**2))))
    for x,expected in [(0,30),(24,24)]:
        z=band_range(p,x,.00001)
        assert max(abs(z[0]+expected),abs(z[1]-expected))<.01
    a,b,pairs=build('pear',width=108,spacing=13,aspect=.8,thickness=.55)
    print(f'ellipse hand checks within 0.01 mm; variant: {len(a)+len(b)} parts, {len(pairs)} pairs')


if __name__=='__main__':
    for name in ('pear','fish','ridge'):
        check_edition(ROOT/'examples'/name)
    failure_controls()
