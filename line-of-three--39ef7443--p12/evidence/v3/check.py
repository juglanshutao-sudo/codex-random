"""Analytic and PDF-raster verification of the inverse budget."""
import json
import math
from pathlib import Path
import subprocess
import sys
from PIL import Image

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from reread import Plate
from budget import inverse_budget

for name,low,high,target,coord,inv in (
        ("ink",80,150,1,math.log,math.exp),
        ("focus",10,30,.2,lambda v:1/v,lambda q:1/q),
        ("trim",13,22,.15,lambda v:v,lambda q:q)):
    file=root/"demo"/name/"plate.svg"
    p=Plate(file)
    c=p.rulers["C"]
    (y0,a),(y1,b)=c.by_y[0],c.by_y[-1]
    # Global analytical scale calibrated solely at the two printed end labels.
    slope=(coord(b)-coord(a))/(y1-y0)
    rb=inverse_budget(p,low,high,target)
    delta=rb["allowed_middle_mm"]
    worst,worst_declared=0,0
    for i in range(1201):
        value=low+(high-low)*i/1200
        for sign in (-1,1):
            worst=max(worst,abs(inv(coord(value)+sign*slope*delta)-value))
            worst_declared=max(worst_declared,abs(inv(coord(value)+sign*slope*rb['declared_middle_mm'])-value))
    assert worst <= target+1e-8
    print(name,'band',low,high,'target',target,'budget mm',delta,
          'worst certified',worst,'worst declared',worst_declared,'declared pass',rb['certified'])

folder=root/"demo/ink/budget"
info=subprocess.check_output(["pdfinfo",str(folder/"budget.pdf")],text=True)
assert "595.276 x 841.89 pts (A4)" in info
im=Image.open(folder/"budget.png").convert("RGB")
scale=100/25.4
def sample_axis(a,b,fixed,vertical=False):
    lengths=[]
    for off in (-1,0,1):
        row=round(fixed*scale)+off
        hits=[]
        for pos in range(round(a*scale)-3,round(b*scale)+4):
            point=(row,pos) if vertical else (pos,row)
            if max(im.getpixel(point))<155:
                hits.append(pos)
        if hits and max(hits)-min(hits)<len(hits)+2:
            lengths.append(max(hits)-min(hits))
    return max(lengths)/scale

wx=sample_axis(19,119,240)
hy=sample_axis(229,249,163,True)
assert abs(wx-100)<.6 and abs(hy-20)<.6
# Directly classify the brown dot and the green filled locus in the raster plot.
brown=[]; green=[]
for y in range(round(117*scale),round(177*scale)):
    for x in range(round(29*scale),round(114*scale)):
        r,g,b=im.getpixel((x,y))
        if r>120 and 30<g<110 and 10<b<90 and r>1.6*g:
            brown.append((x,y))
        if (r,g,b)==(214,230,217):
            green.append((x,y))
assert len(brown)>40 and len(green)>1000
cx=sum(x for x,y in brown)/len(brown)
cy=sum(y for x,y in brown)/len(brown)
assert not any(abs(x-cx)<8 and abs(y-cy)<8 for x,y in green)
print('PDF A4 single card; calibration spans mm',round(wx,3),round(hy,3),
      'brown dot centroid px',round(cx,1),round(cy,1),'safe-fill pixels',len(green))
