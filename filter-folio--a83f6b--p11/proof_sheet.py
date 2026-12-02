"""Build a proof card with a located, magnified signed residual for each filter."""
from pathlib import Path
import csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parent
proof=root/'examples/tide-proof'
sheet=Image.new('RGB',(1032,720),'#eeeae2')
d=ImageDraw.Draw(sheet)

def label(x,y,s,size,color='#242831'):
    d.text((x,y),s,font=ImageFont.load_default(size),fill=color)

def paste(filename,x,y,w,h):
    with Image.open(proof/filename) as im:
        sheet.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))

# The shared detail is the wider, high-contrast foreground portion of the pier.
box=(85,267,201,331)
label(24,11,'Filter Folio',36)
label(748,25,'Tide study   /   two-filter proof',18)
d.line((24,65,1008,65),fill='#333840')
paste('composite.png',24,84,600,360)
d.rectangle((24+box[0]-2,84+box[1]-2,24+box[2]+2,84+box[3]+2),outline='white',width=2)
d.rectangle((24+box[0]-1,84+box[1]-1,24+box[2]+1,84+box[3]+1),outline='#25222d',width=1)
label(24,452,'HIGH WATER / LOW WATER',23)
label(24,482,'A signal pier crosses the exposed channels of the ebb tide.',16)
for idx,(view,title) in enumerate([('red','Red filter   /   high water'),('cyan','Cyan filter   /   low water')]):
    y=84+idx*219
    paste(view+'-proof.png',668,y,297,178)
    label(668,y+180,title,18)

d.line((24,523,1008,523),fill='#605f5f')
with Image.open(root/'examples/tide/red.png') as r, Image.open(root/'examples/tide/cyan.png') as c:
    ids=(np.asarray(r.crop(box),dtype=np.int32)<<8)|np.asarray(c.crop(box),dtype=np.int32)
lut=np.zeros((65536,2))
with (proof/'pairs.csv').open() as csvfile:
    for rec in csv.DictReader(csvfile):
        key=int(rec['red_input'])*256+int(rec['cyan_input'])
        lut[key]=float(rec['red_residual']),float(rec['cyan_residual'])
for j,(x,caption) in enumerate([(24,'Red residual'),(272,'Cyan residual')]):
    err=lut[ids,j]
    zero=np.array([28,31,41])
    ink=np.where(err[:,:,None]>=0,[251,96,66],[38,207,202])
    mag=np.minimum(1,np.abs(err[:,:,None])/.04)
    arr=np.floor(zero*(1-mag)+ink*mag+.5).astype('uint8')
    sheet.paste(Image.fromarray(arr).resize((232,128),Image.Resampling.NEAREST),(x,544))
    label(x,676,caption,16)
label(530,550,'Where the two readings diverge',25)
label(530,590,'2x detail of the boxed pier. Aqua is darker than the target,',15)
label(530,614,'coral is brighter. Both crops saturate at 0.04 linear error.',15)
label(530,655,'Full-resolution error maps use a wider 0.15 scale.',14)
sheet.save(root/'preview.png')
