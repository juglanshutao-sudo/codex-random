"""Build a complete edition or look up the folded origin of an image pixel."""
from argparse import ArgumentParser
from pathlib import Path
from math import isfinite
import csv
import json
import numpy as np
from textile import Setup, BOARDS, field, layer, unfold, textile
from books import board_pdf, folio


def trace(cfg,board,dose,x,y):
    n=cfg.px
    if not (0<=x<n*cfg.cols and 0<=y<n*cfg.rows):
        raise ValueError("pixel outside cloth")
    c,u=divmod(x,n)
    r,v=divmod(y,n)
    if c%2: u=n-1-u
    if r%2: v=n-1-v
    z=layer(cfg,r,c)
    return dict(pixel=[x,y],panel_row_col=[r+1,c+1],layer=z+1,
                folded_px=[u,v],folded_mm=[round(u*cfg.pitch/(n-1),4), round(v*cfg.pitch/(n-1),4)],
                board=board,dose=dose,uptake=float(field(cfg,board,dose,z)[v,u]))


def edition(cfg,doses,out):
    if not all(isfinite(v) and 0<=v<=5 for v in doses) or not doses[0]<doses[1]<doses[2]:
        raise ValueError("choose three increasing finite immersion doses within 0..5")
    out.mkdir(parents=True,exist_ok=True)
    all_images={}
    records=[]
    for key in (*BOARDS,'open'):
        images=[]
        for i,dose in enumerate(doses):
            amount=unfold(cfg,key,dose)
            image=textile(amount)
            images.append(image)
            filename=f'{key}-{i+1}.png'
            image.save(out/filename)
            records.append(dict(file=filename,board=key,dose=dose,mean=float(amount.mean()),
                                white_fraction=float((amount==0).mean())))
        all_images[key]=images
    folio(out/'folio.pdf',cfg,all_images,doses)
    board_pdf(out/'boards.pdf',cfg)
    (out/'register.json').write_text(json.dumps(dict(config=vars(cfg),doses=doses,boards=BOARDS,swatches=records),indent=2)+'\n')
    with (out/'foldmap.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['panel_row','panel_col','layer_from_top','mirror_x','mirror_y'])
        for r in range(cfg.rows):
            for c in range(cfg.cols):
                writer.writerow([r+1,c+1,layer(cfg,r,c)+1,c%2,r%2])


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--cols',type=int,default=5)
    p.add_argument('--rows',type=int,default=3)
    p.add_argument('--pitch',type=float,default=48,help='fold pitch in mm')
    p.add_argument('--px',type=int,default=192,help='pixels per panel')
    p.add_argument('--doses',type=float,nargs=3,default=[0.9,1.65,2.7])
    p.add_argument('--out',type=Path,default=Path('edition'))
    p.add_argument('--trace',type=int,nargs=2,metavar=('X','Y'))
    p.add_argument('--board',choices=[*BOARDS,'open','sealed'],default='drift',help='board for trace query')
    p.add_argument('--dose',type=float,default=2.7,help='relative immersion for trace query')
    a=p.parse_args()
    try:
        cfg=Setup(a.cols,a.rows,a.pitch,a.px)
        if a.trace is not None:
            print(json.dumps(trace(cfg,a.board,a.dose,*a.trace),indent=2))
        else:
            edition(cfg,a.doses,a.out)
    except ValueError as e:
        p.error(str(e))


if __name__=='__main__':main()
