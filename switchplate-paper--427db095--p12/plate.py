"""Create a 1:1 KLE switch-position proof. All geometry is in mm, +y down."""
import argparse
import csv
import json
import math
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from itertools import combinations
from xml.etree import ElementTree as ET

from geometry import rotate, rectangle, classify, EPS
from publish import publish
from sheets import write_pdf, tile_grid, sheet_plan, OVERLAP


@dataclass
class Key:
    id: str
    source: str
    label: str
    x: float
    y: float
    angle: float
    corners: list


def number(v, loc, positive=False):
    if type(v) not in (float, int) or abs(v) > 10000 or not math.isfinite(v):
        raise ValueError(f'{loc}: expected a finite number within +/- 10000')
    if positive and v < 0.001:
        raise ValueError(f'{loc}: expected at least 0.001')
    return v


def decode(rows, pitch, width, height):
    if not isinstance(rows, list):
        raise ValueError('$: expected an array of KLE rows')
    for param, value in [('pitch', pitch), ('hole width', width), ('hole height', height)]:
        number(value, param, True)
    x = y = rx = ry = angle = 0
    w = h = 1
    keys = []
    for r, row in enumerate(rows):
        if r == 0 and isinstance(row, dict):
            continue
        if not isinstance(row, list):
            raise ValueError(f'$[{r}]: expected row array')
        for k, item in enumerate(row):
            loc = f'$[{r}][{k}]'
            if isinstance(item, str):
                dx, dy = rotate(x+w/2-rx, y+h/2-ry, angle)
                cx, cy = pitch*(rx+dx), pitch*(ry+dy)
                if max(abs(cx), abs(cy)) > 1e6 or len(keys) >= 1024:
                    raise ValueError(f'{loc}: exceeds proof limit (1 km, 1024 switches)')
                keys.append(Key(f'K{len(keys)+1:03}', loc, item, cx, cy, angle,
                                rectangle(cx, cy, width, height, angle)))
                x += w
                w = h = 1
            elif isinstance(item, dict):
                for prop in item:
                    if prop in ('x2','y2','w2','h2') or (prop in ('l','d','g') and item[prop]):
                        raise ValueError(f'{loc}.{prop}: unsupported secondary/stepped/decal/ghost geometry')
                    if prop not in 'r rx ry x y w h a f f2 fa p c t n l d g sm sb st'.split():
                        raise ValueError(f'{loc}.{prop}: unknown key property')
                if k and any(p in item for p in ('rx','ry','r')):
                    raise ValueError(f'{loc}: rotation group must begin a row')
                if 'r' in item:
                    angle = number(item['r'], loc+'.r')
                if 'rx' in item or 'ry' in item:
                    rx = number(item.get('rx',rx), loc+'.rx')
                    ry = number(item.get('ry',ry), loc+'.ry')
                    x, y = rx, ry
                x += number(item.get('x',0), loc+'.x')
                y += number(item.get('y',0), loc+'.y')
                w = number(item.get('w',w), loc+'.w', True)
                h = number(item.get('h',h), loc+'.h', True)
            else:
                raise ValueError(f'{loc}: expected label string or property object')
        x = rx
        y += 1
    if not keys:
        raise ValueError('$: no switches found')
    return keys


def pairs(keys):
    events = []
    for a, b in combinations(keys, 2):
        relation = classify(a.corners, b.corners)
        if relation != 'separate':
            events.append(dict(a=a.id,b=b.id,source_a=a.source,source_b=b.source,relation=relation))
    return events


def write_svg(path, keys, bad, bounds):
    xmin, ymin, xmax, ymax = bounds
    x0, y0 = xmin-6, ymin-7
    w, h = max(105,xmax-xmin+12), ymax-ymin+26
    svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=f'{w:.6f}mm',
                     height=f'{h:.6f}mm',viewBox=f'{x0:.6f} {y0:.6f} {w:.6f} {h:.6f}')
    ET.SubElement(svg,'title').text = 'Switch positions | 1:1 paper proof'
    for key in keys:
        group = ET.SubElement(svg,'g',id=key.id,stroke='#912d20' if key.id in bad else '#222e32',fill='none')
        ET.SubElement(group,'polygon',points=' '.join(f'{x:.6f},{y:.6f}' for x,y in [*key.corners, key.corners[0]]),
                      attrib={'stroke-width':'0.22'})
        x,y = key.x,key.y
        ET.SubElement(group,'path',d=f'M{x-1},{y}h2 M{x},{y-1}v2',attrib={'stroke-width':'0.13'})
    sy = ymax+6
    ET.SubElement(svg,'path',d=f'M{xmin},{sy-1.5}v3 m0,-1.5h50 m0,-1.5v3',
                  fill='none',stroke='#222e32',attrib={'stroke-width':'0.2'})
    ET.SubElement(svg,'text',x=str(xmin),y=str(sy+5),attrib={'font-size':'3','font-family':'sans-serif'}).text = '50 mm  /  actual size  /  switches only'
    ET.ElementTree(svg).write(path,encoding='utf-8',xml_declaration=True)


def export(source, output, pitch, width, height):
    keys = decode(json.loads(source.read_text(encoding='utf-8-sig')), pitch, width, height)
    xs, ys = zip(*(pt for k in keys for pt in k.corners))
    bounds = (min(xs),min(ys),max(xs),max(ys))
    grid = tile_grid(bounds)
    events = pairs(keys)
    bad = {v for e in events for v in (e['a'],e['b'])}
    sheets = sheet_plan(keys,bad,bounds,grid)
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        d = Path(tmp)
        write_pdf(d/'proof.pdf', keys, bad, sheets, grid, pitch, width, height)
        write_svg(d/'plate.svg',keys,bad,bounds)
        with (d/'coordinates.csv').open('w',encoding='utf-8',newline='') as f:
            table = csv.writer(f)
            table.writerow(['id','source','label','x_mm','y_mm','clockwise_deg']+
                           [f'corner{i}_{axis}_mm' for i in range(1,5) for axis in ('x','y')])
            for key in keys:
                table.writerow([key.id,key.source,key.label]+[f'{v:.6f}' for v in
                               (key.x,key.y,key.angle,*(v for p in key.corners for v in p))])
        summary = dict(switches=len(keys), page_grid_columns_rows=grid, pitch_mm=pitch,
                       hole_mm=[width,height], bounds_mm=bounds, tolerance_mm=EPS, contacts=events,
                       overlap_mm=OVERLAP, sheets=sheets)
        (d/'report.json').write_text(json.dumps(summary,indent=2)+'\n')
        publish(d,output)
    return len(keys), len(events), grid


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('layout',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--pitch',type=float,default=19.05,metavar='MM')
    parser.add_argument('--hole',type=float,nargs=2,default=(14,14),metavar=('W_MM','H_MM'))
    args = parser.parse_args()
    try:
        count, conflicts, (cols, rows) = export(args.layout, args.out,args.pitch,*args.hole)
    except (OSError, ValueError) as err:
        parser.exit(2,f'Invalid input/output: {err}\n')
    print(f'{count} switches | {conflicts} contact pairs | {cols} x {rows} A4 sheets')
    sys.exit(1 if conflicts else 0)
