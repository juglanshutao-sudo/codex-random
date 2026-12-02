"""Build the original ink-and-gouache pieces and field paper. Requires Pillow and NumPy."""
from pathlib import Path
import math
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).parent
S = 3
def piece(player, age):
    rng = random.Random(80 + player * 12 + age)
    im = Image.new('RGBA',(112*S,112*S))
    d = ImageDraw.Draw(im)
    def poly(points, fill):
        d.polygon([(round(x*S),round(y*S)) for x,y in points],fill=fill)
    def line(points, fill, width=1):
        d.line([(round(x*S),round(y*S)) for x,y in points],fill=fill,width=max(1,round(width*S)),joint='curve')
    def oval(x,y,rx,ry,fill):
        d.ellipse(tuple(round(a*S) for a in (x-rx,y-ry,x+rx,y+ry)),fill)
    heights=[24,47,77,87]; h=heights[age]
    w=[12,21,35,40][age]; base=91; x=56
    oval(x+2,90,w*.67,3+age,'#384c3a4f'); oval(x,90,w*.40,2+age*.35,'#39463386')
    branch='#493e2c'
    poly([(x-3-age/2,base),(x+.9,base-h*.78),(x+2+age*.4,base-h*.26),(x+3+age,base)],branch)
    line([(x-1,base-1),(x,base-h*.68)],'#bd975d',1.1)
    line([(x-4-age,base+1),(x-1,base-3),(x+2,base-3),(x+5+age,base+1)],branch,1.25)
    if age == 0:
        for side in [-1,1]:
            tip=(x+side*(11 if player else 9),72+(3 if side==1 else 0))
            poly([(x,84),(x+side*3,76),tip,(x+side*9,81)],'#446149' if not player else '#a15037')
            line([(x,84),tip],'#c8b46b',.7)
    elif player == 0:
        for k in range(3+age):
            cy=base-h*.21-k*h*(.105 if age==3 else .13)
            radius=w*(1-k/(4+age))*(.97+rng.random()*.08)
            apex=cy-h*.29
            pts=[(x,apex)]
            for step in range(17):
                f=-1+step/8
                py=cy-abs(f)*3+math.cos(f*math.pi)*h*.05+(2.3 if step%2==0 else -1.7)
                pts.append((x+radius*f,py))
            poly(pts,'#294e3d')
            poly([(x,apex),(x-1,cy+2),(x-radius*.38,cy),(x-radius*.56,cy+1),(x-radius*.66,cy-2),(x-radius,cy-1)],'#547759')
            for j in range(24):
                f=rng.uniform(-.91,.91)
                v=rng.uniform(.36,.96)
                xx=x+f*radius*v; yy=apex+(cy-apex)*v
                line([(xx,yy),(xx+f*3-.6,yy+2.3)],rng.choice(['#79906b','#688363','#3b624c','#a8aa75']),.7)
        line([(x,base-h+1),(x+.8,base-h-1)],'#435843',1.5)
    else:
        for k in range(11+age*5):
            theta=(k+.5)*2.399
            R=math.sqrt((k+.5)/(11+age*5))
            cx=x+math.cos(theta)*R*w*.78
            cy=base-h*.57+math.sin(theta)*R*h*.25
            line([(x,base-h*.14),(x+(cx-x)*.4,base-h*.35),(cx,cy)],branch,1.2+age*.35)
        clumps=[]
        for k in range(19+age*4):
            theta=k*2.399; R=math.sqrt((k+.4)/(19+age*4))
            xx=x+math.cos(theta)*R*w*.74
            yy=base-h*.60+math.sin(theta)*R*h*.24
            clumps.append((xx,yy))
        for xx,yy in sorted(clumps,key=lambda p: -p[1]+p[0]*.52):
            r=rng.uniform(.19,.32)*w
            verts=[]
            for j in range(17):
                theta=j*math.tau/17
                stretch=rng.uniform(.91,1.14)
                verts.append((xx+math.cos(theta)*r*stretch,yy+math.sin(theta)*r*stretch))
            poly(verts,rng.choice(['#ad563b','#bd6744','#c47a4b','#b9683e','#ce8452','#d5915a']))
            for j in range(3):
                lx=xx+rng.uniform(-r*.65,r*.35); ly=yy+rng.uniform(-r*.7,r*.2)
                line([(lx,ly+1),(lx+1.2,ly-.3),(lx+2,ly+.1)],'#e5a96c',.8)
        if age==3:
            line([(x+2,base-h*.25),(x+9,base-h*.4),(x+8,base-h*.49)],branch,1.9)
    if age==3:
        for k in range(6):
            lx=x+rng.uniform(-w*.65,w*.65); ly=base-h*rng.uniform(.35,.7)
            oval(lx,ly,1.3,2,'#e6c37f')
    im.resize((224,224),Image.Resampling.LANCZOS).save(ROOT/f'tree-{player}-{age}.png')
for p in range(2):
    for age in range(4): piece(p,age)

n=860
yy,xx=np.mgrid[:n,:n]
rng=np.random.default_rng(211)
v=2*np.sin(xx/80+yy/120)+2.5*np.sin(xx/37-yy/88)+4*np.sin(yy/195+xx/175)
noise = rng.normal(0,2,(n,n))+v
data=np.clip(np.array([211,213,173])+noise[...,None]*[1.2,1,.76],0,255).astype(np.uint8)
im=Image.fromarray(data).convert('RGBA')
overlay=Image.new('RGBA',im.size); d=ImageDraw.Draw(overlay); rand=random.Random(44)
for k in range(2150):
    x=rand.randrange(n); y=rand.randrange(n); l=rand.randrange(1,5)
    d.line((x,y,x+l,y-1), fill=(81,101,68,rand.randrange(20,48)),width=1)
for k in range(270):
    x=rand.randrange(n); y=rand.randrange(n)
    for j in range(rand.randrange(2,6)):
        dx=rand.randrange(-8,9); dy=rand.randrange(-4,4); h=rand.randrange(2,7)
        d.line((x+dx,y+dy,x+dx+rand.randrange(-3,4),y+dy-h),fill=(88,111,71,rand.randrange(35,78)),width=1)
for k in range(70):
    x=rand.randrange(n); y=rand.randrange(n)
    d.ellipse((x,y,x+rand.randrange(2,6),y+2),fill=(141,126,87,58))
im=Image.alpha_composite(im,overlay).convert('RGB')
im.save(ROOT/'field.webp',quality=76)

# Wide forest plate in two spot inks, clipped into the masthead.
def masthead():
    W,H=760,170
    im=Image.new('RGB',(W,H),'#253e34'); d=ImageDraw.Draw(im); r=random.Random(34)
    for k in range(10):
        points=[(x,43+k*10+15*math.sin(x/88+k*.58)+12*math.sin(x/185-k*.3)-x*.015) for x in range(0,W+4,4)]
        d.line(points,fill='#46604c',width=1)
    d.ellipse((559,21,608,70),fill='#baaa6e')
    def pine(x,y,h,col):
        d.line((x,y,x,y-h),fill=col,width=1)
        for j in range(3):
            w=h*(.22-.045*j); top=y-h*(.68+.15*j); b=y-h*(.12+.20*j)
            d.polygon([(x,top),(x+w,b-2),(x+w*.61,b-3),(x+w*.43,b),(x-w*.36,b+1),(x-w*.68,b-2),(x-w,b-1)],fill=col)
    for k,(y,col,h) in enumerate([(98,'#526b54',22),(125,'#3b5a47',43),(152,'#2c493a',72),(183,'#1b3229',98)]):
        profile=lambda x: y+math.sin(x/106+k)*13+math.sin(x/52+k)*6
        d.polygon([(0,H),(0,profile(0))]+[(x,profile(x)) for x in range(0,W+5,5)]+[(W,H)],fill=col)
        for x in range(0,W+5,max(5,round(h*.27))):
            pine(x+r.randrange(-3,4),profile(x)+3,r.uniform(.42,1.04)*h,col)
    im.save(ROOT/'woodcut.webp',quality=88)
masthead()
