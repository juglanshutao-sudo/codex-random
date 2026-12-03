"""Reproduce the old 101 fold at 16 px/mm in both Git PDFs, measuring actual red ink and blue gauge."""
import json
from pathlib import Path
import subprocess
import fitz
import numpy as np
from scipy import ndimage
from PIL import Image

h=Path(__file__).resolve().parent
repo=h.parents[4]
rel='crease-choir--ad33--p12/river-book.pdf'
ppm=16
def rendered(rev):
    data=subprocess.check_output(['git','-C',repo,'show',rev+':'+rel])
    with fitz.open(stream=data,filetype='pdf') as d:
        assert len(d)==2
        images=[]
        for pg in d:
            assert abs(pg.rect.width*25.4/72-210)<.01
            pix=pg.get_pixmap(matrix=fitz.Matrix(ppm*25.4/72,ppm*25.4/72))
            images.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
        return images[0].crop((0,149*ppm,210*ppm,223*ppm)),images[1].crop((0,223*ppm,210*ppm,297*ppm)).rotate(180)
def fold101(both,dx,dy):
    base,back=both
    view=base.copy()
    start=70*ppm-round(dx*ppm)
    top=-round(dy*ppm)
    view.paste(back.crop((start,top,start+70*ppm,top+74*ppm)),(70*ppm,0))
    return np.asarray(view)
def color(area,triplet,tolerance=40):
    return np.linalg.norm(area.astype(float)-np.array(triplet),axis=2)<tolerance
def chunks(ys):
    return np.split(ys,np.where(np.diff(ys)!=1)[0]+1)
def measure(view,seam):
    x=seam*ppm
    patch=view[21*ppm:58*ppm,x-6*ppm:x+6*ppm]
    ink=color(patch,[170,67,39])
    labels,n=ndimage.label(ink)
    across=bool(set(labels[:,0])&set(labels[:,-1])-{0})
    yy=np.flatnonzero(ink[:,6*ppm-1] & ink[:,6*ppm])
    joint=max(map(len,chunks(yy)),default=0)/ppm
    scale=color(view[7*ppm:25*ppm,x-9*ppm:x+9*ppm],[55,84,107],20)
    left,right=np.split(scale,2,axis=1)
    tick=chunks(np.where(left.any(axis=1))[0]);arrow=chunks(np.where(right.any(axis=1))[0])
    gauge=None
    if len(tick)==7 and len(arrow)==1 and len(arrow[0]):
        gauge=float(arrow[0].mean()-tick[3].mean())/ppm
    return {'x':seam,'connected_crossing_12mm':across,'unbroken_overlap_mm':joint,'gauge_read_mm':gauge}
r={}
snapshots=[]
for ver,rev in [('v1','ff2befc6'),('v3','4fcde593')]:
    boards=rendered(rev)
    rows=[]
    for dx,dy in [(0,0),(0,3),(0,-3),(1.375,2.6875),(-1.8125,-2.4375),(1.9375,-2.9375),(-2,3)]:
        frame=fold101(boards,dx,dy)
        measured=[measure(frame,x) for x in (70,140)]
        rows.append({'middle_dx':dx,'middle_dy':dy,'seams':measured})
        if ver=='v3':
            assert all(t['connected_crossing_12mm'] and t['unbroken_overlap_mm']>=.5 for t in measured)
            assert abs(measured[0]['gauge_read_mm']-dy)<=.12 and abs(measured[1]['gauge_read_mm']+dy)<=.12
        if dx==0 and dy==3:
            if ver=='v1':assert all(t['unbroken_overlap_mm']==0 for t in measured)
            snapshots.append(Image.fromarray(frame[8*ppm:58*ppm,45*ppm:90*ppm]).resize((360,400)))
    r[ver]=rows
combined=Image.new('RGB',(720,400));combined.paste(snapshots[0]);combined.paste(snapshots[1],(360,0));combined.save(h/'p12-final-seam.png')
print(json.dumps(r,indent=2,ensure_ascii=False))
