"""Measure fit on cut lines recovered from the exported PDF, in page millimetres."""
import argparse
import csv
import json
import math
from pathlib import Path

import fitz
import numpy as np
from shapely import Polygon, covers, distance, boundary
from shapely.affinity import affine_transform

UNIT=72/25.4
PIVOT=(105,148.5)


def contacts(page,mirror):
    paths=[p for p in page.get_drawings() if p['fill'] is not None]
    polygons=[]
    for path in paths:
        lines=[part for part in path['items'] if part[0]=='l']
        xy=np.asarray([list(lines[0][1])]+[list(row[2]) for row in lines])/UNIT
        if mirror:
            xy[:,0]=210-xy[:,0]
        poly=Polygon(xy)
        if not poly.is_valid:
            raise ValueError('Crossing contours in PDF')
        polygons.append(poly)
    return polygons


class Pair:
    def __init__(self,pdf_path,ids):
        with fitz.open(pdf_path) as pdf:
            self.bed=contacts(pdf[0],False)
            self.lid=contacts(pdf[1],True)
        if len(self.bed)!=len(ids) or len(self.lid)!=len(ids):
            raise ValueError('Source stroke count differs from PDF')
        self.names=[item['id'] for item in ids]
        self.bed_raised=np.array([a.area<b.area for a,b in zip(self.bed,self.lid)])
        if np.any(self.bed_raised!=[item['sign']>0 for item in ids]):
            raise ValueError('Cutting PDF does not match input polarity')
        gaps=distance(boundary(self.bed),boundary(self.lid))
        self.margin=float(np.min(gaps))
        self.radius=max(np.linalg.norm(np.asarray(p.exterior.coords)-PIVOT,axis=1).max() for p in self.lid)
        if self.measure(0,0,100):
            raise ValueError('Nominal cut lines already collide')

    def measure(self,dx,dy,scale_pct):
        k=scale_pct/100
        matrix=[k,0,0,k,(1-k)*PIVOT[0]+dx,(1-k)*PIVOT[1]+dy]
        moved=[affine_transform(p,matrix) for p in self.lid]
        fits=np.where(self.bed_raised,covers(moved,self.bed),covers(self.bed,moved))
        failed={}
        for j in np.flatnonzero(~fits):
            raised,socket=(self.bed[j],moved[j]) if self.bed_raised[j] else (moved[j],self.bed[j])
            failed[self.names[j]]=raised.difference(socket).area
        return failed


def scan(pair,axis,direction):
    # Each row brackets first detected collision along an axis; guard against
    # aliasing by walking outward first, then bisecting the first failing interval.
    step=.02
    def args(value):
        return (direction*value if axis=='x' else 0,direction*value if axis=='y' else 0,
                100+direction*value if axis=='scale' else 100)
    previous=0
    for index in range(1,151):
        end=index*step
        if pair.measure(*args(end)):
            break
        previous=end
    else:
        raise ValueError('No collision in scan range')
    for _ in range(9):
        mid=(previous+end)/2
        if pair.measure(*args(mid)):
            end=mid
        else:
            previous=mid
    first=pair.measure(*args(end))
    return previous,end,'|'.join(first)


def study(kits,report):
    report.mkdir(parents=True,exist_ok=True)
    with (report/'registration-limits.csv').open('w') as f, (report/'registration-compound.csv').open('w') as g:
        results=csv.writer(f)
        grid=csv.writer(g)
        results.writerow(['id','axis','direction','last_fit_abs','first_contact_abs','first_strokes','baseline_gap_mm','max_lid_radius_mm'])
        grid.writerow(['id','dx_mm','dy_mm','lid_scale_pct','bound_displacement_mm','conservative_fit','clashing_strokes','outside_area_mm2'])
        for idx,pair in kits:
            for axis in ('x','y','scale'):
                for sign in (-1,1):
                    low,high,names=scan(pair,axis,sign)
                    results.writerow([idx,axis,sign,f'{low:.6f}',f'{high:.6f}',names,f'{pair.margin:.6f}',f'{pair.radius:.4f}'])
            for dx in (-.3,0,.3):
                for dy in (-.2,0,.2):
                    for scale in (99.7,100.,100.3):
                        fails=pair.measure(dx,dy,scale)
                        displacement=math.hypot(dx,dy)+abs(scale/100-1)*pair.radius
                        safe=displacement<pair.margin
                        if safe and fails:
                            raise AssertionError('Conservative bound contradicted by polygon overlay')
                        grid.writerow([idx,dx,dy,scale,round(displacement,5),safe,'|'.join(fails),round(sum(fails.values()),6)])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,default=Path('input/nights.json'))
    cli.add_argument('--plates',type=Path,default=Path('plates'))
    cli.add_argument('--report',type=Path,default=Path('evidence'))
    cli.add_argument('--offset',type=float,nargs=2,metavar=('X_MM','Y_MM'))
    cli.add_argument('--scale',type=float,default=100,help='lid as percent of bed linear scale')
    args=cli.parse_args()
    if not np.isfinite(args.scale) or not 90<=args.scale<=110:
        cli.error('Lid scale must be within 90–110 percent')
    if args.offset is not None and (not np.isfinite(args.offset).all() or max(map(abs,args.offset))>10):
        cli.error('Offsets must be finite and within ±10 mm')
    works=json.loads(args.source.read_text())['works'][:3]
    kits=[(w['id'],Pair(args.plates/f'{w["id"]}-pair.pdf',w['strokes'])) for w in works]
    if args.offset is None:
        study(kits,args.report)
        print('18 axial thresholds and 81 combined trials measured.')
    else:
        for idx,pair in kits:
            result=pair.measure(*args.offset,args.scale)
            print(idx,json.dumps({k:round(v,6) for k,v in result.items()}) if result else 'clear')


if __name__=='__main__':
    main()
