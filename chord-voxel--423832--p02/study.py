"""Deterministic paired experiment. All four fields receive the same world-space rays."""
import csv
import json
import math
import random
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from statistics import mean

from geometry import Grid, Ray, cell_oracle, clipped, integral, midpoint, trace

SHAPE = (12,8,6)
SEEDS = (7,29,101)
METRICS = ('dda','mid4','mid16','mid64','matched')
FIELDS = ('uniform','sheet','checker','pockets')


def phantom(name,x,y,z):
    if name == 'uniform':
        return 2
    if name == 'sheet':
        return 7 * (x == 4)
    if name == 'checker':
        return 1 + 4*((x+y+z)%2)
    return 9 * ((x-6)**2 + (y-4)**2 + (z-3)**2 <= 4 or (x,y,z) == (2,1,1))


def dataset(seed,origin,spacing):
    rng = random.Random(seed)
    for index in range(24):
        a,b = [[F(rng.randrange(-32,(n+2)*16),16) for n in SHAPE] for _ in range(2)]
        if index % 2 == 0:
            a[0],b[0] = -1, SHAPE[0]+1
        if index % 3 == 0:
            a,b = b,a
        def world(pt):
            return [o + h*u for o,h,u in zip(origin,spacing,pt)]
        yield index, Ray(world(a),world(b))


def rows():
    for layout, spacing, origin in [('isotropic',(1,1,1),(0,0,0)),
                                     ('stretched',(F(1,2),2,3),(-3,11,-7))]:
        grids = {name: Grid(SHAPE,origin,spacing,[phantom(name,x,y,z)
                      for z in range(SHAPE[2]) for y in range(SHAPE[1]) for x in range(SHAPE[0])])
                 for name in FIELDS}
        for seed in SEEDS:
            for index,ray in dataset(seed,origin,spacing):
                geometry = grids['uniform']
                cuts, boxes = trace(geometry,ray), cell_oracle(geometry,ray)
                rev_ray = Ray(ray.end,ray.start)
                backward = trace(geometry,rev_ray)
                bnd = clipped(geometry,ray)
                chord_width = sum(c.stop-c.start for c in cuts)
                length_ok = chord_width == (bnd[1]-bnd[0] if bnd else 0)
                reversal_ok = [(c.cell,1-c.stop,1-c.start) for c in reversed(cuts)] == [
                               (c.cell,c.start,c.stop) for c in backward]
                for field,grid in grids.items():
                    truth = math.fsum(ray.length(c.stop-c.start)*float(grid.value(c.cell)) for c in boxes)
                    row = dict(layout=layout,seed=seed,ray=index,field=field,visits=len(cuts),
                               geometry_ok=int(cuts == boxes and length_ok and reversal_ok),oracle=truth,
                               dda=integral(grid,ray,cuts))
                    for budget in (4,16,64):
                        row[f'mid{budget}'] = midpoint(grid,ray,budget)
                    row['matched'] = midpoint(grid,ray,max(1,len(cuts)))
                    yield row


def summarize(records):
    groups = defaultdict(list)
    for row in records:
        groups[row['field']].append(row)
    metrics = {}
    for field,group in groups.items():
        summary = {}
        for method in METRICS:
            errors = sorted(abs(r[method]-r['oracle']) for r in group)
            summary[method] = dict(mae=mean(errors),p95=errors[math.ceil(.95*len(group))-1],
                                   maximum=errors[-1],
                                   missed_positive=sum(r['oracle']>0 and r[method]==0 for r in group))
        metrics[field] = dict(rows=len(group),positive=sum(r['oracle']>0 for r in group),
                              methods=summary)
    h1 = all(r['geometry_ok'] and abs(r['dda']-r['oracle']) <= 1e-10*max(1,abs(r['oracle']))
             for r in records)
    h2 = all(metrics[f]['methods']['dda']['mae'] < metrics[f]['methods']['mid16']['mae']
             for f in FIELDS if f != 'uniform')
    uniform_ok = all(abs(r['mid16']-r['oracle']) <= 1e-10*max(1,abs(r['oracle']))
                     for r in groups['uniform'])
    return dict(seeds=list(SEEDS),rows=len(records),unique_geometry_rows=len(records)//len(FIELDS),
                mean_cells_for_intersecting_rays=mean(r['visits'] for r in records if r['visits']),
                h1_pass=h1,h2_pass=h2 and uniform_ok,uniform_control_pass=uniform_ok,fields=metrics)


def run_benchmark(out):
    records = list(rows())
    summary = summarize(records)
    out = Path(out)
    out.mkdir(parents=True,exist_ok=True)
    with (out/'rays.csv').open('w',newline='',encoding='utf8') as f:
        writer = csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    return summary
