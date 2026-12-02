"""Render two original, deterministic relief-print illustrations (Pillow optional)."""
import math
from pathlib import Path
import random
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
S = 2
W, H = 600, 480
IVORY = '#e5ddbc'
INK = '#193f36'
DARK = '#12382e'
PALE = '#b5bc98'
RED = '#d8674c'

def plate(kind):
    rng = random.Random(kind)
    canvas = Image.new('RGB',(W*S,H*S),INK)
    d = ImageDraw.Draw(canvas)
    def line(points, fill, width=1):
        d.line([(round(x*S),round(y*S)) for x,y in points],fill,width=round(width*S),joint='curve')
    def polygon(points,fill):
        d.polygon([(round(x*S),round(y*S)) for x,y in points], fill)
    def ellipse(box,fill=None,outline=None,width=1):
        d.ellipse([round(v*S) for v in box],fill=fill,outline=outline,width=round(width*S))
    # Thin drystone contours: as if the inked block had been cleared by hand.
    for row in range(71):
        y=42+row*5.5
        pts=[]
        for x in range(35,569,4):
            bend=17*math.sin(x/82+y/60)+7*math.sin(x/40-row/11)
            pts.append((x,y+bend))
        for at in range(0,len(pts)-1,8):
            if rng.random()>.14:
                line(pts[at:at+rng.randint(4,11)],'#37564a',rng.choice([.5,1]))
    if kind=='letter':
        # A weathered blue doorplate with two rusted nail holes behind the letter.
        plate=[(102,88),(485,69),(503,257),(114,280)]
        polygon(plate,'#416d69')
        line(plate+[plate[0]],'#b8ba97',2)
        for k in range(69):
            y=94+k*2.39
            x=rng.randrange(111,400)
            line([(x,y),(min(482,x+rng.randrange(10,126)),y-4)],'#75918a',.64)
        for x,y in [(124,108),(468,91)]:
            ellipse((x-12,y-12,x+12,y+12),'#784a39')
            ellipse((x-5,y-5,x+5,y+5),DARK)
        # The unsealed envelope in the foreground; use bilinear coordinates for hatching.
        a,b,c,e=(61,195),(444,123),(505,352),(121,426)
        def uv(u,v):
            return (a[0]+u*(b[0]-a[0])+v*(e[0]-a[0]),a[1]+u*(b[1]-a[1])+v*(e[1]-a[1]))
        polygon([a,b,c,e],IVORY)
        for k in range(650):
            u,v=rng.random(),rng.random()
            line([uv(u,v),uv(min(1,u+rng.random()*.07),v)],rng.choice(['#c6c4a7','#c1b594','#e9e2c3']),.5)
        join=uv(.5,.64)
        line([e,uv(.43,.52)],INK,2)
        line([c,uv(.57,.52)],INK,2)
        line([a,join,b],INK,3)
        line([uv(.03,.01),uv(.5,.61),uv(.97,.01)],'#8f967b',1.3)
        # Return postmark printed through the paper and out onto the plate.
        cx,cy=422,287
        for r in (39,34):
            ellipse((cx-r,cy-r,cx+r,cy+r),None,RED,2.5)
        line([(401,287),(438,279)],RED,4)
        line([(408,277),(401,287),(412,290)],RED,3)
        for i in range(4):
            line([(459+j,278+i*7+3*math.sin(j/11)) for j in range(75)],RED,1.7)
    else:
        # Fabric swatch, striped warp and weft; cut edges intentionally irregular.
        cloth=[(85,175),(372,87),(514,293),(237,391)]
        polygon(cloth,'#c5bd98')
        def uv(u,v):
            return (85+287*u+152*v,175-88*u+216*v)
        for i in range(80):
            line([uv(i/80,0),uv(i/80,1)],'#768575',1.2)
        for i in range(68):
            line([uv(0,i/68),uv(1,i/68)],'#88927c',1)
        for i in range(12):
            a=i/15+.08
            line([uv(a,.53),uv(a+.041,.53)],DARK,3)
        # Curved sewing thread passes through the elongated eye in the metal needle.
        def bezier(a,b,c,e):
            return [tuple((1-t)**3*a[j]+3*(1-t)**2*t*b[j]+3*(1-t)*t*t*c[j]+t**3*e[j] for j in (0,1)) for t in [i/80 for i in range(81)]]
        thread=bezier((55,301),(34,381),(259,453),(234,359))+bezier((234,359),(200,275),(115,370),(173,379))+bezier((173,379),(224,385),(416,90),(432,105))+bezier((432,105),(459,48),(549,97),(516,155))
        line(thread,RED,4)
        polygon([(155,357),(420,100),(439,89),(445,89),(446,96),(432,114)],IVORY)
        line([(157,357),(434,105)],DARK,1.3)
        line([(427,107),(439,95)],DARK,4)
        line([(428,105),(438,99)],RED,2)
    # Fine irregular wood grain, kept subordinate to subject.
    for i in range(4300):
        x,y=rng.uniform(0,W),rng.uniform(0,H)
        if canvas.getpixel((int(x*S),int(y*S))) == (25,63,54):
            line([(x,y),(x+rng.uniform(.3,2.2),y)],'#315044',.55)
    canvas.resize((750,600),Image.Resampling.LANCZOS).save(ROOT/'assets'/f'{kind}.webp',quality=89,method=5)

if __name__=='__main__':
    for subject in ('letter','needle'):
        plate(subject)
