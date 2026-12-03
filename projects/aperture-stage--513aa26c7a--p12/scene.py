"""Exact integration of first material hits on a finite front-plane field."""
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from geometry import project_edge, loose_parts


def number(value, low, high):
    if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError(f"expected finite number in [{low}, {high}]")
    return value


def validate(s):
    if not isinstance(s,dict) or s.get('format')!='paper-stage/1':
        raise ValueError('unknown scene format')
    number(s.get('cell_mm'),1,15)
    number(s.get('opening_fraction',.5),0,1)
    layers=s.get('layers')
    if not isinstance(layers,list) or not 2<=len(layers)<=8:
        raise ValueError('2..8 layers required')
    shape=None
    for i,l in enumerate(layers):
        if not isinstance(l,dict) or not isinstance(l.get('name'),str) or not l['name'].strip():
            raise ValueError('layer needs a name')
        if not re.fullmatch('#[a-fA-F0-9]{6}',str(l.get('ink'))):
            raise ValueError('ink must be #RRGGBB')
        rows=l.get('rows')
        if not isinstance(rows,list) or not 3<=len(rows)<=48 or not all(isinstance(a,str) for a in rows):
            raise ValueError('3..48 grid rows required')
        w,h=len(rows[0]),len(rows)
        if not 3<=w<=64 or any(len(a)!=w or set(a)-set('#.') for a in rows):
            raise ValueError('invalid rectangular #/. grid')
        if shape and shape!=(w,h):
            raise ValueError('layers must have equal size')
        shape=w,h
        if '.' in rows[0]+rows[-1] or any(a[0]!='#' or a[-1]!='#' for a in rows):
            raise ValueError('preserve a one-cell mounting frame')
        number(l.get('gap_before_mm'),1 if i else 0,100 if i else 0)
    if not isinstance(s.get('eye'),dict):
        raise ValueError('eye required')
    for key in ('x_mm','y_mm'):
        number(s['eye'].get(key),-1000,1000)
    number(s['eye'].get('distance_mm'),10,3000)
    return s


def read(path):
    return validate(json.loads(Path(path).read_text(encoding='utf8')))


def size(s):
    rows=s['layers'][0]['rows']
    return len(rows[0])*s['cell_mm'],len(rows)*s['cell_mm']


def depths(s):
    z=0
    for layer in s['layers']:
        z+=layer['gap_before_mm']
        yield z


def edges(extent, cell, eye, d, zs):
    coords={0.,extent}
    for z in zs:
        for i in range(round(extent/cell)+1):
            p=project_edge(i*cell,eye,d,z)
            if 0<p<extent:
                coords.add(p)
    return sorted(coords)


def analyse(s):
    """All rays inside one tile hit the same cells, so midpoint classification is exact."""
    w,h=size(s)
    c=s['cell_mm']
    layers=s['layers']
    ex,ey,d=[s['eye'][k] for k in ('x_mm','y_mm','distance_mm')]
    zs=list(depths(s))
    xs,ys=edges(w,c,ex,d,zs),edges(h,c,ey,d,zs)
    scales=[1+z/d for z in zs]
    areas=[defaultdict(float) for _ in layers]
    tiles=[]
    escaped=0.
    for top,bottom in zip(ys,ys[1:]):
        mid_y=(top+bottom)/2
        grid_y=[math.floor((ey+(mid_y-ey)*scale)/c) for scale in scales]
        runs=[]
        for left,right in zip(xs,xs[1:]):
            mid_x=(left+right)/2
            area=(right-left)*(bottom-top)
            winner=None
            for i,layer in enumerate(layers):
                y=grid_y[i]
                x=math.floor((ex+(mid_x-ex)*scales[i])/c)
                rows=layer['rows']
                if 0<=y<len(rows) and 0<=x<len(rows[y]) and rows[y][x]=='#':
                    areas[i][x,y]+=area
                    winner=i
                    break
            if winner is None:
                escaped+=area
            if runs and runs[-1][2]==winner:
                runs[-1]=(runs[-1][0],right,winner)
            else:
                runs.append((left,right,winner))
        tiles.extend((l,top,r-l,bottom-top,i) for l,r,i in runs if i is not None)
    results=[]
    for i,layer in enumerate(layers):
        cells=[dict(x=x,y=y,front_mm2=a,sheet_mm2=a*scales[i]**2) for (x,y),a in sorted(areas[i].items())]
        total=sum(row.count('#') for row in layer['rows'])*c*c
        seen=sum(p['sheet_mm2'] for p in cells)
        results.append(dict(layer=i+1,name=layer['name'],depth_mm=zs[i],material_mm2=total,
                            visible_sheet_mm2=seen,material_visible_pct=100*seen/total,
                            visible_front_mm2=sum(p['front_mm2'] for p in cells),
                            visible_cells=cells,loose_components=loose_parts(layer['rows'])))
    return dict(width_mm=w,height_mm=h,eye=s['eye'],escaped_front_mm2=escaped,
                front_open_mm2=w*h-results[0]['visible_front_mm2'],layers=results),tiles


def edit_rect(s,index,rect,material):
    if not 1<=index<=len(s['layers']):
        raise ValueError('layer out of range')
    units=[v/s['cell_mm'] for v in rect]
    if any(not math.isfinite(u) or abs(u-round(u))>1e-8 for u in units):
        raise ValueError('align rectangle to the cell grid')
    x,y,w,h=map(round,units)
    rows=s['layers'][index-1]['rows']
    if min(x,y)<0 or min(w,h)<1 or x+w>len(rows[0]) or y+h>len(rows):
        raise ValueError('rectangle outside grid')
    for j in range(y,y+h):
        rows[j]=rows[j][:x]+material*w+rows[j][x+w:]
    validate(s)
