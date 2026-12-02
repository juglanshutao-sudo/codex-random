"""Render an original two-ink courier rook engraving using Pillow."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw

random.seed(71)
S = 3
canvas = Image.new("RGBA",(360*S,257*S))
ink="#423328"
copper="#9a7052"
def path(points,fill=None,stroke=ink,width=1):
    seq=[]
    for op,*vals in points:
        if op=="Z": seq.append(seq[0])
        elif op in ("M","L"): seq.append(tuple(vals))
        elif op=="C":
            x0,y0=seq[-1];x1,y1,x2,y2,x3,y3=vals
            for i in range(1,19):
                t=i/18;u=1-t
                seq.append((u**3*x0+3*u*u*t*x1+3*u*t*t*x2+t**3*x3,u**3*y0+3*u*u*t*y1+3*u*t*t*y2+t**3*y3))
    coords=[(int(x*S),int(y*S)) for x,y in seq]
    d=ImageDraw.Draw(canvas)
    if fill: d.polygon(coords,fill)
    if stroke: d.line(coords,fill=stroke,width=max(1,int(S*width)),joint="curve")
def line(seq,color=ink,w=1):
    ImageDraw.Draw(canvas).line([(int(x*S),int(y*S)) for x,y in seq],fill=color,width=max(1,int(S*w)),joint="curve")
def ellipse(box,fill=None,stroke=ink,w=1):
    ImageDraw.Draw(canvas).ellipse(tuple(int(z*S) for z in box),fill,stroke,width=max(1,int(S*w)))
# Ghost postal cancellation behind bird; interrupted motion lines.
for inset in (0,4,13):
    ellipse((187+inset,26+inset,307-inset,146-inset),None,"#b9a785",.7)
for i in range(55):
    angle=i/55*2*math.pi
    line([(247+r*math.cos(angle),86+r*math.sin(angle)) for r in (50,53)],"#b9a785",.5)
for row in range(4):
    y=126+row*6
    line([(x,y+2*math.sin(x/11+row/3)) for x in range(256,342)],"#b9a785",.6)
# Tail plumage, individual vanes.
for i in range(6):
    ex,ey=19+i*3,207+i*4
    path([("M",139,131+i*1.4),("C",107,161,61,194,ex,ey),("C",ex-5,ey+7,89,202,147,159+i*1.4),("Z",)],"#584636",ink,1.2)
    line([(ex+4,ey),(64,194+i*2),(133,150+i)],"#bdac88",.9)
# Torso, neck, head, bill.
body=[("M",71,185),("C",100,146,130,116,162,101),("C",185,90,199,81,204,65),("C",208,48,220,42,234,44),("C",249,45,255,54,258,63),("L",284,71),("L",260,75),("C",256,83,255,88,251,95),("C",247,110,252,129,241,147),("C",226,176,193,189,165,185),("C",134,190,111,180,71,185),("Z",)]
path(body,"#493a2d",ink,1.9)
# Engraved short neck and chest strokes, clipped to original bird.
mask=canvas.copy()
base=canvas.copy()
canvas=Image.new("RGBA",canvas.size)
path(body,"#ffffff",None)
sil=canvas.getchannel("A")
canvas=Image.new("RGBA",canvas.size)
for j in range(24):
    for k in range(23):
        x=99+k*7+random.uniform(-3,3);y=45+j*6+random.uniform(-2,2)
        le=random.uniform(5,15)
        path([("M",x,y),("C",x-.9,y+3,x-3,y+le*.65,x-6,y+le)],None,random.choice(["#a28d69","#8c7859","#746448","#c4b28d"]),random.uniform(.5,1))
inklayer=canvas;canvas=base;canvas.alpha_composite(Image.composite(inklayer,Image.new("RGBA",canvas.size),sil))
# Wing coverts fold over elongated black primaries.
for i in range(11):
    off=i*3.7;ex,ey=54+i*6,191+i*.7
    path([("M",186+off*.5,105+i*2),("C",173+off*.4,125+i*2,109+off,169+i*2,ex,ey),("C",70+off,187+i,145+off,167+i*2,190+off*.5,123+i*2),("Z",)],"#544433",ink,1)
    path([("M",ex+6,ey-1),("C",105+off,174+i,153+off,139+i*2,181+off*.5,117+i*2)],None,"#c8b38d",.75)
for tier in range(3):
    for i in range(9-tier):
        x,y=147+i*6+tier*7,126-i*2.9-tier*5
        path([("M",x,y),("C",x+8,y-2,x+11,y+2,x+9,y+7),("C",x+5,y+13,x-8,y+20,x-17,y+20),("C",x-11,y+14,x-6,y+7,x,y),("Z",)],"#65513b",ink,.8)
        path([("M",x-13,y+18),("C",x-4,y+15,x+3,y+7,x+4,y+4)],None,"#c7b18a",.75)
ellipse((240,56,248,64),"#c4ad81",ink,1);ellipse((242,58,247,63),ink,ink,.6);ellipse((244,58,246,60),"#eee0c4",None)
line([(254,64),(282,71),(258,70)],"#c0a783",.9)
# Paired talons and tied dispatch.
for x,y in ((176,178),(201,176)):
    line([(x,y),(x-2,191),(x+6,205),(x+16,208)],ink,2.8)
    line([(x+5,204),(x-2,208),(x-5,213)],ink,1.8)
    line([(x+7,205),(x+13,204),(x+20,210)],ink,1.5)
path([("M",137,211),("L",226,203),("L",231,216),("L",141,226),("Z",)],"#d9c6a0",ink,1.4)
for i in range(4):line([(144,214+i*2.6),(226,206+i*2.7)],"#957957",.65)
ellipse((135,210,146,227),"#baa47b",ink,1);ellipse((138,214,143,223),None,ink,.65)
for x in (176,179,182):line([(x,207),(x+4,220)],ink,1.6)
canvas.resize((720,514),Image.Resampling.LANCZOS).save(Path(__file__).with_name("rook.png"),optimize=True)
