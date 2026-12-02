"""Raster contact sheet and calibration microscope, generated from the delivered PDF."""
from pathlib import Path
import fitz
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
doc=fitz.open(ROOT/'print/after-the-lido.pdf')
def page_image(n,px_per_mm):
    z=px_per_mm*25.4/72
    p=doc[n].get_pixmap(matrix=fitz.Matrix(z,z),alpha=False)
    return Image.frombytes('RGB',(p.width,p.height),p.samples)

sheet=Image.new('RGB',(840,594),'white')
for j,n in enumerate((0,3)): sheet.paste(page_image(n,2),(420*j,0))
sheet.save(ROOT/'evidence'/'print-pair.png')
base=page_image(0,16/3).convert('L');film=page_image(3,16/3).convert('L')
out=Image.new('RGB',(710,310),'#f4f0e6')
d=ImageDraw.Draw(out)
font=ImageFont.load_default(size=14)
d.text((14,10),'REGISTRATION PROOF  /  actual PDF layers, simulated placement',fill='#192e38',font=font)
for j,name in enumerate(('TOP LEFT','TOP RIGHT','BOTTOM LEFT','BOTTOM RIGHT')):
    d.text((154+j*136,44),name,fill='#192e38',font=font)
for i,(name,dx,shear,stretch) in enumerate([
    ('B / 0.75 mm',4,0,0),('Half slot',2,0,0),
    ('Skew / 0.396 deg',0,4/579,0),('Stretch / 0.45%',0,0,.0045)]):
    yy=74+i*55
    d.text((14,yy+3),name,fill='#192e38',font=font)
    for j,(y,x0) in enumerate(((288,0),(288,832),(867,0),(867,832))):
        cx=151+j*136
        patch=Image.new('L',(128,15))
        for x in range(128):
            for row in range(15):
                py=y+row-7; u=x0+x
                fx=round((u-dx-(py-288)*shear)/(1+stretch))
                v=base.getpixel((80+u,py))*film.getpixel((80+fx,py))//255
                patch.putpixel((x,row),v)
        out.paste(patch,(cx,yy))
        for k,l in enumerate('ABCD'):d.text((cx+k*32+10,yy+17),l,fill='#192e38',font=font)
out.save(ROOT/'evidence'/'registration-proof.png')
