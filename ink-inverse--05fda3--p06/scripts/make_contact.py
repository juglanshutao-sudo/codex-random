"""Make a read-only side-by-side contact sheet for the bundled demonstration."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]/'examples/demo'
sheet=Image.new('RGB',(982,826),'#f5f2eb')
draw=ImageDraw.Draw(sheet)
def label(x,y,s,size=14,serif=False):
    path='/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf' if serif else '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
    draw.text((x,y),s,font=ImageFont.truetype(path,size),fill='#272c37')
label(23,10,'Soundings  /  Separation proof',37,True)
label(25,63,'GRACoL TR 006-2007   /   CM   /   160% ink ceiling   /   33 levels',14)
for k,(path,title) in enumerate([
    ('soundings.png','01  TARGET   /   sRGB'),('separation/proof.png','02  MODEL PROOF'),
    ('separation/heat.png','03  PRINT RECIPE   /   DELTA E00'),('separation/plate-1.png','04  PROCESS CYAN'),
    ('separation/plate-2.png','05  PROCESS MAGENTA'),('separation/outside.png','06  OUTSIDE   /   WHITE = > 4')]):
    x=23+k%3*318
    y=103+k//3*353
    label(x,y,title,12)
    with Image.open(ROOT/path) as im:
        preview=im.convert('RGB').resize((259,308),Image.Resampling.LANCZOS)
    sheet.paste(preview,(x,y+24))
    draw.rectangle((x,y+24,x+258,y+331),outline='#a9a7a4')
for i,(col,threshold) in enumerate([('#f5f0de','0'),('#e88135','4'),('#7a1a37','8+')]):
    x=659+i*70
    draw.rectangle((x,800,x+20,812),fill=col,outline='#aaa5a0')
    label(x+24,798,threshold,12)
label(23,796,'MODEL OUTPUT   /   580 x 690 px   /   300 dpi',13)
sheet.save(ROOT/'contact.jpg',quality=89,subsampling=0)
