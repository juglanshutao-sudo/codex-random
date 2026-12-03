"""Independent blind inputs through the standalone CLI. Writes only temporary reports."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
THETA = math.degrees(math.atan2(3, 4))


def csvfile(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerows(rows)


def saved(path):
    return (json.loads((path/'report.json').read_text()),
            {r['ref']:r for r in csv.DictReader(io.StringIO((path/'parts.csv').read_text()))},
            [e.text for e in ElementTree.parse(path/'overlay.svg').iter('{http://www.w3.org/2000/svg}title')])


def run(cad, cpl, cfg, out, code):
    p = subprocess.run([sys.executable,'-B',str(ROOT/'placement.py'),str(cad),str(cpl),str(cfg),
                        '--out',str(out)], capture_output=True, text=True)
    assert p.returncode == code,(p.returncode,p.stdout,p.stderr)
    return saved(out) if code < 2 else p.stderr


def blind(folder, variant):
    cad = [['Ref','Package','PosX','PosY','Rot','Side']]
    cpl = [['Designator','Mid X','Mid Y','Layer','Rotation']]
    cfg = {'cad_unit':'mm','cpl_unit':'mm','position_mm':0.03,'fiducial_mm':0.02,'angle_deg':0.1,
           'fiducials':{},'angles':{},'package_offsets':{'LED':{'evidence':'reviewed assembly fixture','deg':-7}}}
    for side, tag in [('top','T'),('bottom','B')]:
        cfg['fiducials'][side] = [tag+k for k in ('A','B','C','D')]
        cfg['angles'][side] = {'cad':{'sense':'cw','zero_ccw_deg':90},
                               'cpl':{'sense':'ccw','zero_ccw_deg':-15}}
        s = 1 if side=='top' else -1
        originals = [('A',0,0),('B',3,4),('C',-4,5),('D',6,2),('Q',2,1),('J',20,7)]
        for k,x,y in originals:
            if variant=='flat' and tag=='B' and k in 'CD':
                x,y = (6,8) if k=='C' else (9,12)
            if variant=='coincident' and tag=='T' and k=='B':
                x,y = 0,0
            ref = tag+k
            pkg = 'LED' if k!='J' or variant!='unknown' else 'uncharacterized'
            cad.append([ref,pkg,x,y,107,side])
            if variant=='missing' and ref=='BJ':
                continue
            gx = 31 + (4*x-3*s*y)/5
            gy = -8 + (3*x+4*s*y)/5
            if variant=='late' and ref=='BD':
                gy += .3
            # Closed-form bearing oracle, independent of implementation's transformed rays.
            exported = (THETA + s*(90-107) - 7 +15) % 360
            cpl.append([ref,gx,gy,side,exported])
    d=folder/variant
    d.mkdir()
    csvfile(d/'a.csv',cad)
    csvfile(d/'b.csv',cpl)
    (d/'p.json').write_text(json.dumps(cfg))
    code = 2 if variant=='coincident' else 0 if variant=='clear' else 1
    return run(d/'a.csv',d/'b.csv',d/'p.json',d/'out',code)


def main():
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        real=ROOT/'fixtures/opulo'
        files = [real/'ftp-top.pos',real/'cpl.csv',real/'profile.json']
        report,rows,marks = run(*files,d/'opulo',1)
        assert report['counts']=={'ok':81,'position':1,'rotation':1}
        assert float(rows['R10']['dx_mm'])==.5 and float(rows['D2']['delta_deg'])==90
        for role,f in zip(('cad','cpl','profile'),files):
            assert report['inputs'][role]['sha256']==hashlib.sha256(f.read_bytes()).hexdigest()
        assert len(marks)==166
        print('Opulo 83 original CAD records: 81 ok, R10 +0.5 mm, D2 +90 deg; 166 reopened SVG marks and 3 input digests checked')
        r,rows,_=blind(d,'clear')
        assert r['frames']['top']['selected']=='proper' and r['frames']['bottom']['selected']=='mirrored'
        assert all(row['status']=='ok' for row in rows.values())
        print('Non-axis-aligned top and bottom: all 12 pass; CAD CW with shifted zero and factory zero converted')
        r,rows,_=blind(d,'flat')
        assert r['frames']['bottom']['status']=='ambiguous'
        assert rows['BQ']['dx_mm']=='' and rows['BQ']['delta_deg']==''
        print('Collinear bottom holdouts: ambiguous, no BQ residual or angle')
        r,rows,_=blind(d,'late')
        assert r['frames']['bottom']['status']=='inconsistent'
        print('Second bottom holdout +0.3 mm: inconsistent')
        assert 'coincident' in blind(d,'coincident')
        print('Coincident fit pair: input error')
        r,rows,_=blind(d,'unknown')
        assert all(rows[k]['status']=='angle_unknown' and rows[k]['delta_deg']=='' for k in ('TJ','BJ'))
        print('Both missing package offsets: unknown angles retained, no numeric angle verdict')
        r,rows,marks=blind(d,'missing')
        row=rows['BJ']
        print('Missing-CPL blind spot:',row['status'],'CAD=',row['cad_x_mm'],row['cad_y_mm'],
              'expected=',repr(row['expected_x_mm']),repr(row['expected_y_mm']),
              'SVG marks=',len([m for m in marks if m.startswith('BJ ·')]))
        du=ROOT/'fixtures/duplex'
        _,rows,marks=run(du/'cad.csv',du/'cpl.csv',du/'profile.json',d/'duplex',1)
        print('Public duplex C9:',rows['C9']['status'],'expected=',repr(rows['C9']['expected_x_mm']),
              'SVG marks=',len([m for m in marks if m.startswith('C9 ·')]))
        assert not (d/'coincident/out').exists()


if __name__=='__main__':
    main()
