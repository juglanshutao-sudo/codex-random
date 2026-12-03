"""World-aligned enlargements and alignment map from persisted phase assets."""
import csv
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from reference import polygons,line_arrays,windings
from sampling import read_asset,bilinear
from phase import HOLE_WINDOW

base=Path('demo/phases')
summary=json.loads(Path('evidence/phase-summary.json').read_text())
rows=list(csv.DictReader(open('evidence/phase-sweep.csv')))
shape=json.loads(Path('examples/keel.json').read_text())
starts,ends=line_arrays(polygons(shape))
paper='#f4f1e9'
ink='#203634'
muted='#506563'
green='#137565'
yellow='#f2d495'
rust='#b0472b'
im=Image.new('RGB',(1120,967),paper)
d=ImageDraw.Draw(im)


def label(x,y,s,size,color=ink):
    d.text((x,y),s,fill=color,font=ImageFont.load_default(size=size))


def patch(asset,box,pixel_size):
    x0,y0,x1,y1=box
    w,h=pixel_size
    xx=x0+(np.arange(w)+.5)*(x1-x0)/w
    yy=y1-(np.arange(h)+.5)*(y1-y0)/h
    if asset is None:
        inside=np.array([windings(starts,ends,y,xx)%2!=0 for y in yy])
    else:
        tex,view,band=asset
        inside=bilinear(tex,view,band,xx[None,:],yy[:,None])>=0
    mask=Image.fromarray(inside.astype('uint8')*255)
    return Image.composite(Image.new('RGB',(w,h),ink),Image.new('RGB',(w,h),yellow),mask)


label(37,20,'CONTOUR FIELD   /   ALIGNMENT STUDY',15,green)
label(35,48,'One grid, 64 alignments',42)
label(38,111,'24 x 24 texels     /     Half-range 6     /     Fixed vector outline and world scale',18,muted)
d.line((37,151,1084,151),fill=ink,width=1)
positions=[38,305,572,839]
names=['Vector outline','Origin','Sealed window','Open centre']
keys=[None,'origin','sealed','open']
for idx,(x,name,key) in enumerate(zip(positions,names,keys)):
    item=summary['cases'][key] if key else None
    asset=read_asset(base/key/'field.json') if key else None
    label(x,169,name,24)
    phase=f"Phase ({item['ix']}/8, {item['iy']}/8)" if item else 'Continuous reference'
    label(x,205,phase,16,muted)
    # Square aperture zoom; a separated cross marks the true hole centre.
    w,h=218,218
    y=244
    im.paste(patch(asset,HOLE_WINDOW,(w,h)),(x,y))
    cx,cy=x+w//2,y+h//2
    for ax,ay,bx,by in [(-9,0,-4,0),(4,0,9,0),(0,-9,0,-4),(0,4,0,9)]:
        d.line((cx+ax,cy+ay,cx+bx,cy+by),fill='#e67e5c',width=1)
    label(x,474,'5 x 5 units around hole',15,muted)
    dist=item['center_decode'] if item else -1.9
    label(x,499,f'Centre distance {dist:+.3f}',18)
    y,h=551,153
    x0,y0,x1,y1=43.5,82.5,63.5,96.5
    im.paste(patch(asset,(x0,y0,x1,y1),(w,h)),(x,y))
    true_y=y+round((y1-96)*h/(y1-y0))
    for px in range(x,x+w,8):
        d.line((px,true_y,min(x+w-1,px+4),true_y),fill=rust)
    retreat=item['tip_retreat'] if item else 0.
    label(x,714,f'Tip retreat {retreat:.2f} units',18)
d.line((37,758,1084,758),fill=ink,width=1)
# Compact phase map, scaled for all eight rows and columns.
for r in rows:
    ix,iy=int(r['ix']),int(r['iy'])
    xx,yy=39+ix*17,787+(7-iy)*17
    d.rectangle((xx,yy,xx+14,yy+14),fill=green if r['center_open']=='True' else '#c4c6b7')
label(38,928,'x right  /  y up',13,muted)
label(200,785,'Hole centre',23)
label(200,829,f"{summary['center_open_count']} open    /    {summary['center_filled_count']} filled",19)
label(200,866,'Green cells have negative centre distance.',15,muted)
label(200,898,'The orange cross marks the true centre.',15,muted)
label(602,785,'Tip retreat across the 64 phases',23)
label(602,829,f"{summary['tip_best']:.3f} best    /    {summary['tip_worst']:.3f} worst",21)
label(602,866,'Dashed lines mark the vector tip height.',15,muted)
offset=summary['cases']['origin']['window_negative_region']['offset_world']
label(602,898,f'Origin aperture centroid shifted {offset:.3f} world units.',15,muted)
im.save('demo/phase-plate.png')
