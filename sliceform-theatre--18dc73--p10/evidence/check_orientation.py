"""Implementation regression: measure retained orientation ink in the exported PDFs."""
import argparse
import csv
from dataclasses import replace
import hashlib
import json
from math import dist, isclose
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

import fitz
from PIL import Image
import numpy as np

from check_layout import MM, NS, separation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from geometry import build, sweep

# Inkscape PDF path coordinates are rounded. Keep that tolerance separate
# from the minimum clear paper required around ink.
PDF_TOL = .015
INK_CLEARANCE = .38


def edges(points):
    return zip(points, points[1:] + points[:1])


def inside(point, perimeter):
    x, y = point
    hit = False
    for (a, b), (c, d) in edges(perimeter):
        if (b > y) != (d > y) and x < a + (y-b)*(c-a)/(d-b):
            hit = not hit
    return hit


def bbox(points):
    xs, ys = zip(*points)
    return (min(xs), min(ys), max(xs), max(ys))


def word_box(word):
    x0, y0, x1, y1 = (v*MM for v in word[:4])
    return [(x0,y0), (x1,y0), (x1,y1), (x0,y1)]


def clearance(a, b):
    return min(separation(p, q, r, s) for p, q in edges(a) for r, s in edges(b))


def pdf_points(drawing):
    items = drawing['items']
    assert all(item[0] == 'l' for item in items), 'unexpected non-linear cut'
    points = [(items[0][1].x*MM, items[0][1].y*MM)]
    for _, start, end in items:
        assert dist(points[-1], (start.x*MM, start.y*MM)) < PDF_TOL, 'disconnected PDF path'
        point = end.x*MM, end.y*MM
        if point != points[-1]:
            points.append(point)
    if dist(points[0], points[-1]) < PDF_TOL:
        points.pop()
    else:
        assert drawing.get('closePath') or drawing['type'] in ('f','fs'), 'open cut line'
    return points


def retained_word(words, token, contour):
    candidates = [word_box(w) for w in words if w[4] == token]
    found = [box for box in candidates if all(inside(p, contour) for p in box)]
    assert len(found) == 1, f'{token}: expected one complete PDF word inside this piece, found {len(found)}'
    return found[0]


def disjoint(a, b):
    return not any(inside(p,b) for p in a) and not any(inside(p,a) for p in b) and clearance(a,b)>PDF_TOL


def check_triangle(points):
    assert len(points) == 3, f'expected a triangular direction marker, got {points}'
    tip, a, b = sorted(points)
    assert a[0] - tip[0] > .3 and abs(a[0]-b[0]) < PDF_TOL
    assert min(a[1], b[1])+PDF_TOL < tip[1] < max(a[1], b[1])-PDF_TOL, 'tip must point left'


def check_guide(page, fixed):
    words = page.get_text('words')
    stations = []
    for plate in fixed:
        # Instructions may repeat A01; the station label is followed by its
        # signed model coordinate in the same text line.
        labels = [w for i,w in enumerate(words[:-1]) if w[4] == plate.id
                  and re.fullmatch(r'[+-]\d+(?:\.\d+)?', words[i+1][4])
                  and float(words[i+1][4]) == plate.station]
        assert len(labels) == 1, f'{plate.id}: placement coordinate not found'
        stations.append(labels[0][3]*MM)
    assert all(a>b for a,b in zip(stations, stations[1:])), 'A01 must be closest to viewer'
    assert any(w[4].strip('/').upper() == 'VIEWER' and w[1]*MM > stations[0] for w in words)
    assert any(w[4].upper() == 'FAR' and w[3]*MM < stations[-1] for w in words)
    assert any(w[4]=='NEAR' and w[1]*MM > stations[0] for w in words), 'missing viewer-side NEAR label'
    text = ' '.join(page.get_text().lower().split())
    for wording in ('slots down','printed b face towards right','towards the viewer on the a01 side'):
        assert wording in text, 'missing orientation convention: '+wording
    # The guide arrow must point down the printed -Y direction near A01.
    triangles = [d for d in page.get_drawings() if d['type']=='f' and len(d['items']) in (2,3)]
    assert len(triangles)==1, 'expected one filled NEAR arrow on placement'
    triangle = triangles[0]
    base1,base2,tip = sorted(pdf_points(triangle),key=lambda p:p[1])
    assert abs(base1[1]-base2[1])<PDF_TOL and tip[1]>base1[1]+1
    assert min(base1[0],base2[0])<tip[0]<max(base1[0],base2[0]) and base1[1]>stations[0]
    return tuple(round(c*255) for c in triangle['fill'])


def check_assembly_arrow(file, color):
    """Read the top-view arrow itself from the assembly raster."""
    with Image.open(file) as image:
        raster = np.asarray(image.convert('RGB'))
    ink = np.all(raster[:raster.shape[0]//2, :raster.shape[1]//2] == color,axis=2)
    # Find the long continuous shaft. The head is widest near the bottom of
    # that component and tapers to a final downward point.
    ys, xs = np.where(ink)
    assert len(ys), 'no assembly orientation ink found'
    x = int(np.bincount(xs).argmax())
    rows = np.flatnonzero(ink[:,x])
    runs = np.split(rows,np.flatnonzero(np.diff(rows)>1)+1)
    shaft = max(runs,key=len)
    assert len(shaft)>40
    widths = [np.count_nonzero(ink[y,max(0,x-18):x+19]) for y in shaft]
    assert max(widths) >= 8 and widths[-1] < max(widths)/2
    assert widths.index(max(widths)) > .65*len(shaft), 'assembly arrow must point towards the viewer at the bottom'


def check_edition(folder):
    model = json.loads((folder/'model.json').read_text())
    fixed, moving, _ = build(model['shape'], **model['settings'])
    thickness = model['settings']['thickness']
    by_id = {plate.id: plate for plate in fixed+moving}
    read_back = {}
    clear_to_paper, clear_to_id, clear_arrow_word = [], [], []
    abbreviated = []
    cuts = sorted(folder.glob('cut-*.svg'))
    with fitz.open(folder/'templates.pdf') as doc:
        assert len(doc) == len(cuts)+1
        arrow_color = check_guide(doc[0], fixed)
        check_assembly_arrow(folder/'assembly.png', arrow_color)
        for page_no, source in enumerate(cuts, 1):
            page = doc[page_no]
            words = page.get_text('words')
            drawings = page.get_drawings()
            outlines = [d for d in drawings if d['type'] == 's' and len(d['items'])>8]
            arrow_paths = [pdf_points(d) for d in drawings if d['type'] in ('f', 'fs')
                           and d['fill'] and max(d['fill']) < .8 and d['fill_opacity'] > .8
                           and 2 <= len(d['items']) <= 3 and all(i[0]=='l' for i in d['items'])]
            root = ET.parse(source).getroot()
            piece_paths = [p for p in root.findall('s:path[@id]', NS) if p.get('id') in by_id]
            assert len(outlines)==len(piece_paths), f'{source}: cut-outline count differs'
            for path in piece_paths:
                name = path.get('id')
                plate = by_id[name]
                src_pts = [tuple(map(float,p.split(','))) for p in re.findall(r'[-\d.]+,[-\d.]+',path.get('d'))]
                expected = bbox(src_pts)
                matches = [d for d in outlines if all(abs(x*MM-y)<PDF_TOL for x,y in zip(d['rect'],expected))]
                assert len(matches) == 1 and name not in read_back, f'{name}: ambiguous or absent PDF contour'
                contour = pdf_points(matches[0])
                origin_x = src_pts[0][0]-plate.polygon[0][0]
                origin_y = src_pts[0][1]+plate.polygon[0][1]
                extent = (max(x for x,y in contour)-min(x for x,y in contour))/2
                read_back[name] = replace(plate,extent=extent,polygon=[(x-origin_x,origin_y-y) for x,y in contour])
                if plate.family != 'B':
                    continue
                group = root.find(f's:g[@id="orientation-{name}"]', NS)
                assert group is not None and group.find('s:polygon', NS) is not None, f'{name}: missing retained direction group'
                direction = group.findtext('s:text', namespaces=NS)
                assert direction in ('N','NEAR'), f'{name}: no readable orientation word'
                if direction=='N':
                    abbreviated.append(name)
                    assert 'N on small strips' in doc[0].get_text(), 'missing abbreviation in placement guide'
                label, near = retained_word(words, name, contour), retained_word(words, direction, contour)
                enclosed = [p for p in arrow_paths if all(inside(x,contour) for x in p)]
                assert len(enclosed)==1, f'{name}: expected one filled triangle on the paper'
                arrow = enclosed[0]
                check_triangle(arrow)
                assert max(x for x,y in arrow) <= min(x for x,y in near) + PDF_TOL, f'{name}: arrow and word order'
                assert disjoint(label,near) and disjoint(label,arrow) and disjoint(near,arrow), f'{name}: overlapping ink boxes'
                half_cut = matches[0]['width']*MM/2
                edge_gap = min(clearance(box,contour) for box in (label,near,arrow))-half_cut
                id_gap = min(clearance(label,near),clearance(label,arrow))
                arrow_gap = clearance(arrow,near)
                assert min(edge_gap,id_gap) >= INK_CLEARANCE, (name, 'edge / ID clearance',edge_gap,id_gap)
                assert arrow_gap > PDF_TOL, (name, 'arrow touches NEAR',arrow_gap)
                clear_to_paper.append(edge_gap)
                clear_to_id.append(id_gap)
                clear_arrow_word.append(arrow_gap)
    assert read_back.keys() == by_id.keys() and len(clear_to_id)==len(moving)
    a = [read_back[p.id] for p in fixed]
    b = [read_back[p.id] for p in moving]
    # Verify the PDF really has slot walls at the documented stations and
    # depths before using its contours to exercise the two insertions.
    with (folder/'joints.csv').open() as file:
        rows = list(csv.DictReader(file))
    joint_pairs = {(r['A_fixed'],r['B_descends']) for r in rows}
    assert joint_pairs == {(p.id,q.id) for p in a for q in b
                           if abs(p.station)<q.extent and abs(q.station)<p.extent}
    for r in rows:
        for piece,centre,stop in [('A_fixed','x_mm','A_stop_mm'),('B_descends','y_mm','B_stop_mm')]:
            poly = read_back[r[piece]].polygon
            for sign in (-1,1):
                u = float(r[centre]) + sign*float(r['slot_width_mm'])/2
                assert min(dist((u,float(r[stop])),v) for v in poly) < PDF_TOL, (r[piece],'slot corner')
    first = [p.id for p in a if (p.id,b[0].id) in joint_pairs]
    hits = sweep(a,b,thickness)
    assert all(hit[2] < PDF_TOL for hit in hits), ('correct installation collides', hits)
    reverse_b = [replace(p,polygon=[(-u,z) for u,z in p.polygon]) for p in b]
    collisions = [h for h in sweep(a,reverse_b,thickness) if h[2]>=PDF_TOL]
    blocked = set(h[1] for h in collisions)
    shape = model['shape']
    if shape in ('fish','pear'):
        assert not blocked, ('symmetric control collides',collisions)
    if shape == 'ridge' and model['settings']['width'] in (144,156) and len(b)==9:
        assert blocked == {p.id for p in b}, ('asymmetric reversal escaped detection',blocked)
    central = [h for h in collisions if h[:2]==('A02','B05')]
    settings = model['settings']
    if shape=='fish' and settings['width']==112 and settings['spacing']==6 and settings['aspect']==.75:
        assert 'B02' in abbreviated, 'small B02 should carry the compact direction mark'
    elif (shape, settings['width'], settings['spacing']) in [('ridge',144,12),('ridge',156,13),('pear',92,12),('pear',108,13),('fish',142,12)]:
        assert not abbreviated, ('full NEAR label expected', abbreviated)
    if shape=='ridge' and settings['width']==144 and settings['spacing']==12 and settings['thickness']==.38 and settings['clearance']==.16 and settings['relief']==.08:
        expected = {1:13.797, 1.15:15.879}.get(settings['aspect'])
        if expected is not None:
            assert len(central)==1 and isclose(central[0][2],expected,abs_tol=PDF_TOL)
    if shape=='pear' and settings['width']==92 and settings['spacing']==12:
        assert first==['A02','A03','A04']
    if shape=='pear' and settings['width']==108 and settings['spacing']==13:
        assert first==['A01','A02','A03','A04','A05']
    print(f'{folder.name}: {len(b)} retained IDs and left arrows; full NEAR {len(b)-len(abbreviated)}, compact N {abbreviated}; '
          f'min ink-to-cut {min(clear_to_paper):.3f} mm, ID-to-direction {min(clear_to_id):.3f} mm, '
          f'arrow-to-word {min(clear_arrow_word):.3f} mm; right-way obstruction 0 above {PDF_TOL:g} mm; '
          f'reversed obstructions {len(blocked)}/{len(b)} B strips; B01 meets {first[0]}..{first[-1]}'
          + (f', A02/B05 {central[0][2]:.3f} mm' if central else ''))


def run_defaults():
    for name in ('ridge','pear','fish'):
        check_edition(ROOT/'examples'/name)
    with tempfile.TemporaryDirectory() as target:
        base = Path(target)
        def export_check(shape, subdir, *options):
            edition = base/subdir
            subprocess.run([sys.executable,'-B',str(ROOT/'theatre.py'),shape,str(edition),
                            *options,'--pdf'],check=True,capture_output=True)
            check_edition(edition)
            return edition

        export_check('ridge','ridge-tall','--aspect','1.15')
        export_check('pear','pear-13mm','--width','108','--spacing','13','--aspect','.8','--thickness','.55')
        export_check('fish','fish-compact','--width','112','--spacing','6','--aspect','.75')
        variant = export_check('ridge','ridge-13mm','--width','156','--spacing','13','--aspect','.92','--thickness','.45')
        cli = [sys.executable,'-B',str(ROOT/'theatre.py'),'ridge']
        before = {p.name:hashlib.sha256(p.read_bytes()).digest() for p in variant.iterdir()}
        repeat = subprocess.run([*cli,str(variant),'--pdf'],capture_output=True)
        assert repeat.returncode==2 and b'already exists' in repeat.stderr
        assert {p.name:hashlib.sha256(p.read_bytes()).digest() for p in variant.iterdir()}==before
        invalid = subprocess.run([*cli,str(base/'invalid'),'--spacing','13','--pdf'],capture_output=True)
        assert invalid.returncode==2 and b'edge bridge' in invalid.stderr and not (base/'invalid').exists()
        subprocess.run([*cli,str(base/'invalid'),'--aspect','1.15','--pdf'],check=True,capture_output=True)
        with fitz.open(base/'invalid'/'templates.pdf') as retry:
            assert len(retry)==4 and 'NEAR' in retry[0].get_text()
        print('CLI protection: repeat preserved every file; invalid narrow bridge left no output; corrected retry at the same path produced four PDF pages.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('edition',nargs='*',type=Path,help='exported directory with templates.pdf')
    args=parser.parse_args()
    if args.edition:
        for folder in args.edition:
            check_edition(folder)
    else:
        run_defaults()
