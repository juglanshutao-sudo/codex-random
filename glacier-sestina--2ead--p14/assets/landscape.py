"""Draw an original two-ink glacial valley woodcut. Requires Pillow for regeneration."""
from PIL import Image, ImageDraw
import math
import random
from pathlib import Path
rng = random.Random(36)
W,H=760,760
out=Image.new('RGB',(W,H),'#dce9df')
d=ImageDraw.Draw(out)
def line(points,fill,width=1):
    d.line(points,fill=fill,width=width)
def mountain(points,base,shadow,snow,cut):
    d.polygon(points+[(W,H),(0,H)],fill=base)
    for (x,y),(x2,y2) in zip(points,points[1:]):
        if x2<=x: continue
        bottom = [(x2+16,y2+55),(x2-10,y2+104),(x+18,y+200)]
        d.polygon([(x,y),(x2,y2)]+bottom, fill=shadow if y<y2 else base)
        if y<y2:
            d.polygon([(x,y),(x2,y2),(x2+15,y2+49),(x2-6,y2+30),(x+13,y+43),(x+14,y+71)], fill=snow)
        for _ in range(int((x2-x)*1.6)):
            xx=rng.uniform(x,x2); yy=y+(xx-x)*(y2-y)/(x2-x)+rng.random()**1.35*220
            ln=rng.uniform(3,23); tilt=0.45 if y2>y else -0.62
            line([(xx,yy),(xx+ln*tilt,yy+ln)],cut)
def path(points,x):
    for (a,b),(c,e) in zip(points,points[1:]):
        if a<=x<=c:return b+(e-b)*(x-a)/(c-a)
    return points[-1][1]
for y in range(24,210,8):
    for _ in range(5):
        x=rng.randint(5,W); line([(x,y),(x+rng.randint(6,37),y)],'#c0d6cf')
mountain([(0,252),(62,220),(100,228),(162,180),(195,204),(252,136),(288,158),(333,107),(359,138),(402,167),(455,128),(496,163),(525,144),(583,181),(632,128),(685,181),(760,153)],'#abc9c0','#89afa8','#f4f3dd','#a0bfb5')
mountain([(0,262),(47,225),(90,232),(161,137),(177,154),(193,142),(248,215),(272,204),(316,248),(372,281),(424,257),(465,224),(504,234),(564,170),(592,193),(624,154),(676,205),(701,180),(760,217)],'#7ea69b','#528e85','#ecead0','#6a9c91')
mountain([(0,226),(41,252),(97,204),(138,164),(152,145),(197,196),(235,254),(312,303),(348,326),(376,350),(431,314),(467,302),(506,254),(538,259),(596,203),(632,184),(676,214),(716,160),(760,128)],'#659587','#366f65','#e2e7d1','#56887b')
# Moraine floors and braided glacier, in oblique perspective.
d.polygon([(0,310),(94,287),(168,301),(233,319),(298,325),(377,349),(457,321),(589,314),(760,272),(760,H),(0,H)],fill='#75a495')
for n in range(5200):
    yy=rng.randrange(300,H); xx=rng.randrange(W)
    slope=(xx-W*.54)*.001
    if yy<350 and abs(xx-W*.52)<250 and yy<336:continue
    ln=rng.uniform(2,13); line([(xx,yy),(xx+ln,yy+slope*ln)],rng.choice(['#83aa99','#699989','#87ae9f']))
spine=[(345,399,1),(365,364,7),(386,374,13),(410,427,17),(430,472,19),(450,424,25),(476,356,33),(508,315,44),(543,376,57),(581,490,66),(629,495,83),(676,382,103),(724,309,127),(760,320,145)]
def edge(y):
    for (y0,x0,w0),(y1,x1,w1) in zip(spine,spine[1:]):
        if y0<=y<=y1:
            r=(y-y0)/(y1-y0);r=r*r*(3-2*r)
            return x0+(x1-x0)*r,w0+(w1-w0)*r
for yy in range(345,H):
    xx,ww=edge(yy); line([(xx-ww,yy),(xx+ww,yy)],'#d4e5cf',1)
for i in range(38):
    t=rng.uniform(-.93,.93)
    for yy in range(rng.randrange(350,720),H,1):
        xx,ww=edge(yy); x=xx+ww*t+math.sin(yy*.037+i)*ww*.026
        if (yy+i*6)%41<31: d.point((int(x),yy),fill='#81b4a8')
for bank in [-1,1]:
    for j in range(14):
        pts=[]
        for yy in range(408+j,760,2):
            xx,ww=edge(yy);x=xx+bank*(ww+1+j*4*(.2+ww/120))+math.sin(yy*.08)*1.5
            pts.append((x,yy))
        line(pts,'#579080')
def crag(ridge, hue, hatch):
    d.polygon(ridge+[(W,H),(0,H)],fill=hue)
    for _ in range(3700):
        x=rng.uniform(0,W);top=path(ridge,x);y=rng.uniform(top,H)
        z=rng.uniform(2,14);line([(x,y),(x+z,y-z*.7)],hatch)
crag([(0,414),(27,441),(56,444),(72,467),(122,484),(146,510),(182,527),(205,558),(257,605),(288,633),(311,653),(327,678),(301,704),(254,729),(216,760),(760,760)],'#396f63','#4c7e6d')
crag([(0,760),(483,760),(524,729),(563,715),(582,676),(606,670),(648,640),(662,614),(691,582),(720,571),(742,542),(760,539)],'#345f57','#47766a')
# Woodcut grain belongs to the pigment; avoid raster noise across the reading surface.
for _ in range(11000):
    x=rng.randrange(W);y=rng.randrange(H);p=out.getpixel((x,y)); delta=rng.choice([-10,-6,9])
    d.point((x,y),fill=tuple(min(255,max(0,k+delta)) for k in p))
out.save(Path(__file__).with_name('valley.webp'),quality=90)
