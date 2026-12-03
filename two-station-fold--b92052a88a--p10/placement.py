"""Reproject the same printed ink after moving the eye around its baseline station."""
import csv
from pathlib import Path
import numpy as np
from PIL import Image
from reportlab.lib.units import mm
from optics import Camera, view, source_pixels
from printkit import Page, INK, ACCENT

OFFSETS=(-10,-5,0,5,10)
LONGEST=800
NAMES=('left','right')

def study(cfg,strip,owners,frames,images,dest):
    rows=[]
    worst={}
    for k,key in enumerate(NAMES):
        ex,ez=cfg[key]
        peak=-1
        target=None
        for dz in OFFSETS:
            for dx in OFFSETS:
                camera=Camera((ex+dx,ez+dz))
                pixels,metrics,u,v=view(cfg,strip,owners,camera,frames[k],k,longest=LONGEST)
                if target is None:target=source_pixels(images[k],frames[k],u,v)
                error=float(np.abs(pixels.astype(int)-target.astype(int)).mean())
                row={'station':key,'dx_mm':dx,'dz_mm':dz,'eye_x_mm':ex+dx,'eye_z_mm':ez+dz,
                     **metrics,'mean_abs_rgb_error_0_255':error}
                rows.append(row)
                if error>peak:
                    peak=error;worst[key]=row
                    worst_pixels=pixels
        Image.fromarray(worst_pixels).save(Path(dest)/f'{key}-misplaced.png')
    with (Path(dest)/'eye-grid.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    placement_pdf(Path(dest)/'placement.pdf',cfg,rows,worst)
    return worst

def placement_pdf(path,cfg,rows,worst):
    p=Page(path,cfg['paper'])
    p.text(13,13,'TWO STATION FOLD   /   VIEWING GUIDE',9,'Helvetica-Bold',ACCENT)
    p.text(13,27,'How precisely should I stand?',25,'Helvetica-Bold')
    p.text(13,35,'Each cell moves the eye, aims it at the same origin, and reprojects the same printed ink.',10)
    p.text(13,42,'Read spill (%) above, RGB error (0-255) below. Stronger shading marks larger RGB error.',9)
    for i,key in enumerate(NAMES):
        start=13+i*(p.w-23)/2
        sx,sz=cfg[key]
        p.text(start,57,key.upper()+' STATION',11,'Helvetica-Bold',ACCENT)
        p.text(start,64,f'Nominal eye: x {sx:+g} mm, z {sz:g} mm',9)
        p.text(start+22,77,'Lateral displacement dx (mm)',8,'Helvetica-Bold')
        dx0=start+16;dy0=86;cw=(p.w/2-33)/5;ch=12
        table={(r['dx_mm'],r['dz_mm']):r for r in rows if r['station']==key}
        for j,d in enumerate(OFFSETS):p.text(dx0+j*cw+3,dy0-2,f'{d:+d}',7)
        for j,dz in enumerate(OFFSETS):
            py=dy0+j*ch
            p.text(start+1,py+7,f'{dz:+d}',8,'Helvetica-Bold')
            for c,dx in enumerate(OFFSETS):
                px=dx0+c*cw
                r=table[dx,dz];error=r['mean_abs_rgb_error_0_255']
                # Fixed 0..40 scale permits direct comparison across sides and jobs.
                t=min(1,error/40)
                p.c.setFillColorRGB(1-.17*t,.975-.40*t,.91-.45*t)
                p.c.rect(px*mm,(p.h-py-ch)*mm,cw*mm,ch*mm,fill=1,stroke=0)
                p.box(px,py,cw,ch)
                p.text(px+2,py+4.8,f"{r['wrong_source_pct']:.1f}%",8,'Helvetica-Bold')
                p.text(px+2,py+9.5,f'{error:.1f}',7)
        p.text(start,152,'Rows: depth displacement dz (mm)',8)
        r=worst[key]
        p.text(start,163,'Largest sampled RGB error',10,'Helvetica-Bold')
        p.text(start,170,f"dx {r['dx_mm']:+d} mm, dz {r['dz_mm']:+d} mm   |   error {r['mean_abs_rgb_error_0_255']:.1f}",9)
        p.text(start,176,f"Spill {r['wrong_source_pct']:.1f}%   /   outside sheet {r['outside_sheet_pct']:.1f}%",8)
    p.text(13,p.h-20,'Positive dx goes right; positive dz goes farther forward from the base, away from the print.',9)
    p.text(13,p.h-13,'Simulated sample points at fixed eye height and nominal fold angle. Between-point and physical behaviour can differ.',8)
    p.c.showPage();p.c.save()
