#!/usr/bin/env python3
"""Find the smallest pair of outward eye movements meeting a per-station spill target."""
import argparse
import csv
from dataclasses import dataclass
import itertools
import json
import os
from pathlib import Path
import tempfile
import numpy as np
from fold import read_config
from optics import Camera, PIXELS_PER_MM, centers, edges, ink_owners, pixel_size, strip_x

@dataclass
class Station:
    move: int
    eye: list
    seen: np.ndarray
    front_texels: np.ndarray
    ray_count: int

def prepare(cfg,key,move):
    ex,ez=cfg[key]
    eye=[ex+(-move if key=='left' else move),ez]
    camera=Camera(eye)
    vertices=edges(cfg)
    cols=max(2,round(cfg['face_mm']*PIXELS_PER_MM))
    fractions=centers(cols)
    points=vertices[:-1,None,:]+fractions[None,:,None]*np.diff(vertices,axis=0)[:,None,:]
    face_numbers=np.repeat(np.arange(cfg['faces']),cols)
    ink_u,_=camera.project(points.reshape(-1,2))
    _,hit,_,front=camera.hit(ink_u,vertices)
    seen=(hit==face_numbers)&front
    frame=camera.frame(vertices,cfg['height_mm'])
    width,_=pixel_size(frame)
    rays=frame.u0+centers(width)*(frame.u1-frame.u0)
    _,hit,f,front=camera.hit(rays,vertices)
    xn=strip_x(hit,f,cols,cfg['faces'])
    indices=np.minimum((xn*len(seen)).astype(int),len(seen)-1)
    return Station(move,eye,seen,indices[(hit>=0)&front],width)

def grid(cfg,max_move,step,target):
    offsets=sorted(set(range(0,max_move+1,step))|{max_move})
    stations=[[prepare(cfg,key,d) for d in offsets if abs(cfg[key][0])+d<=3000] for key in ('left','right')]
    n=len(stations[0][0].seen)
    face_numbers=np.repeat(np.arange(cfg['faces']),n//cfg['faces'])
    rows=[]
    for left,right in itertools.product(*stations):
        _,owners=ink_owners(left.seen,right.seen,face_numbers)
        l=100*np.count_nonzero(owners[left.front_texels]!=0)/left.ray_count
        r=100*np.count_nonzero(owners[right.front_texels]!=1)/right.ray_count
        rows.append({'left_move_mm':left.move,'right_move_mm':right.move,
                     'left_wrong_pct':l,'right_wrong_pct':r,'meets_target':bool(max(l,r)<=target)})
    def rank(row):
        a,b=row['left_move_mm'],row['right_move_mm']
        return (a+b,max(row['left_wrong_pct'],row['right_wrong_pct']),max(a,b),a)
    feasible=[row for row in rows if row['meets_target']]
    best=min(feasible,key=rank) if feasible else None
    lowest=min(rows,key=lambda row:(max(row['left_wrong_pct'],row['right_wrong_pct']),rank(row)))
    report={'target_wrong_pct_each':target,'max_outward_mm_each':max_move,'step_mm':step,
            'candidate_pairs':len(rows),'feasible_pairs':len(feasible),'baseline_job':cfg,
            'baseline':rows[0],'status':'feasible' if best else 'infeasible',
            'minimum_motion':best,'lowest_spill':lowest}
    selected=None
    if best:
        selected={**cfg,'left':[cfg['left'][0]-best['left_move_mm'],cfg['left'][1]],
                    'right':[cfg['right'][0]+best['right_move_mm'],cfg['right'][1]]}
    return report,rows,selected

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--job',type=Path,required=True)
    p.add_argument('--max-move-mm',type=int,default=125,help='Maximum outward lateral movement per side, 0..300')
    p.add_argument('--step-mm',type=int,default=5,help='Grid spacing, 1..50 mm. Endpoint is included.')
    p.add_argument('--target-pct',type=float,default=1,help='Maximum wrong-source area percentage in each view')
    p.add_argument('--out',type=Path,required=True,help='New directory for reports and feasible job')
    args=p.parse_args()
    try:
        if args.out.exists():raise ValueError('Choose a new --out directory.')
        if not 0<=args.max_move_mm<=300 or not 1<=args.step_mm<=50 or not 0<=args.target_pct<=100:
            raise ValueError('Use --max-move-mm 0..300, --step-mm 1..50 and --target-pct 0..100.')
        report,rows,selected=grid(read_config(args.job),args.max_move_mm,args.step_mm,args.target_pct)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
            dest=Path(tmp)/'job';dest.mkdir()
            (dest/'search.json').write_text(json.dumps(report,indent=2)+'\n')
            with (dest/'candidates.csv').open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
            if selected:(dest/'selected.json').write_text(json.dumps(selected,indent=2)+'\n')
            os.rename(dest,args.out)
        print(report['status'],f"({report['feasible_pairs']}/{len(rows)} pairs pass).",args.out/'search.json')
        if selected:print('Printable job configuration:',args.out/'selected.json')
    except (ValueError,OSError,TypeError) as exc:
        p.exit(2,f'stations: {exc}\n')

if __name__=='__main__':main()
