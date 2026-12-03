"""Draw the nine original background plates. No external images or fonts."""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
W,H=1160,540
OUT=Path(__file__).resolve().parents[1]/'assets'
def lerp(a,b,t):
    return tuple(round(i*(1-t)+j*t) for i,j in zip(a,b))
def render(kind,r):
    seed=['ferry','mail','glass'].index(kind)*11+r+104
    rng=random.Random(seed)
    sky={'ferry':[(19,43,51),(177,143,103)],'mail':[(39,29,57),(191,123,103)],'glass':[(33,61,63),(175,176,128)]}[kind]
    im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im)
    line=d.line; poly=d.polygon; rect=d.rectangle; circle=d.ellipse
    for y in range(H):
        line((0,y,W,y),fill=lerp(*sky,min(1,y/(H*.70))))
    for _ in range(150):
        x=rng.randrange(W);y=rng.randrange(245)
        if rng.random()>.002*y:
            c=tuple(min(255,v+rng.randrange(13,65)) for v in im.getpixel((x,y)))
            d.point((x,y),c)
    mx=[787,645,895][r];my=[160,113,138][r];rad=47 if kind=='ferry' else 30
    # Blend a radial halo over the vertical sky instead of replacing the sky.
    radius=rad*2
    for yy in range(my-radius,my+radius):
        for xx in range(mx-radius,mx+radius):
            distance=math.hypot(xx-mx,yy-my)
            if rad<=distance<radius:
                opacity=.26*((radius-distance)/(radius-rad))**2
                d.point((xx,yy),lerp(im.getpixel((xx,yy)),(255,220,137),opacity))
    circle((mx-rad,my-rad,mx+rad,my+rad),fill=(238,206,151))
    for k in range(350):
        x=rng.randint(-rad,rad);y=rng.randint(-rad,rad)
        if x*x+y*y<(rad-3)**2:d.point((mx+x,my+y),(213,184,137))
    for j in range(3):
        yy=284+18*j
        pts=[(x,yy + math.sin(x*.008+j+r)*25+math.sin(x*.023+j)*9+rng.uniform(-2,2)) for x in range(-4,W+10,8)]
        poly(pts+[(W,H),(0,H)], fill=lerp(sky[1],(27,48,48),.32+.19*j))
    if kind=='ferry':
        horiz=340
        for y in range(horiz,H):
            line((0,y,W,y),fill=lerp((100,110,96),(26,53,58),(y-horiz)/(H-horiz)))
        for j in range(2500):
            y=rng.randrange(horiz+1,H);x=rng.randrange(W)
            g=(y-horiz)/(H-horiz)
            tint=(186,156,110) if abs(x-mx)<(y-horiz)*.33+25 and rng.random()<.58 else ((130,141,121) if rng.random()<.34 else (43,71,70))
            z=lerp(im.getpixel((x,y)),tint,rng.uniform(.25,.9))
            line((x,y,x+rng.randrange(2,int(g*21+7)),y),fill=z)
        x=[252,387,167][r]; foot=335
        ink=(34,47,46); glint=(225,192,123)
        # Breakwater, granite masonry and the keeper's cottage.
        poly([(-20,322),(x-125,305),(x-53,297),(x+27,306),(x+101,327),(x+202,341),(0,350)],fill=(45,59,56))
        for i in range(200):
            tx=rng.randint(0,x+120);ty=rng.randint(316,340)
            line((tx,ty,tx+rng.randint(4,16),ty-2),fill=(63,71,62))
        poly([(x-25,foot-22),(x-11,177),(x+9,177),(x+24,foot-19)],fill=(175,159,123))
        poly([(x+1,177),(x+10,178),(x+24,foot-19),(x+7,foot-19)],fill=(100,104,87))
        for yy in [213,244,278]:rect((x-5,yy,x-1,yy+8), fill=ink)
        rect((x-16,165,x+15,180),fill=ink)
        rect((x-12,143,x+10,162),fill=(242,209,138))
        for dx in [-12,-4,5,11]:line((x+dx,143,x+dx,166),fill=ink,width=2)
        poly([(x-19,143),(x-1,128),(x+18,143)],fill=ink)
        line((x-1,118,x-1,133),fill=ink,width=2)
        line((x-21,162,x+19,162),fill=ink,width=2)
        for dx in range(-20,21,5):line((x+dx,162,x+dx,173),fill=ink)
        rect((x-93,279,x-41,306),fill=(150,139,109))
        poly([(x-101,281),(x-73,260),(x-37,272),(x-34,281)],fill=ink)
        rect((x-64,286,x-55,299),fill=glint)
        # A real silhouette of the passenger launch with rigging, wheelhouse and wake.
        bx=[827,590,898][r]; by=[415,405,425][r]
        poly([(bx-128,by),(bx+77,by),(bx+125,by-7),(bx+103,by+13),(bx-99,by+17)],fill=(25,44,46))
        poly([(bx-88,by),(bx-76,by-23),(bx+52,by-23),(bx+68,by)],fill=(39,55,51))
        rect((bx-83,by-24,bx+56,by-21),fill=(26,45,46))
        for i in range(9):rect((bx-69+i*14,by-18,bx-61+i*14,by-9),fill=(207,171,111))
        rect((bx-37,by-40,bx-24,by-24),fill=(37,48,47))
        line((bx+28,by-55,bx+28,by-22),fill=ink,width=2)
        line((bx+28,by-52,bx+93,by-1),fill=ink)
        for j in range(22):
            xx=bx-165-rng.randrange(130);yy=by+6+rng.randrange(19)
            line((xx,yy,xx+rng.randrange(10,42),yy),fill=(106,122,111))
    elif kind=='mail':
        ink=(40,41,48)
        for i in range(90):
            x=rng.randrange(W);y=rng.randint(330,510);height=(y-270)*.35
            for tier in [.55,.75,1]:
                poly([(x,y-height*tier),(x-height*.22*tier,y+4-height*(tier-.52)),(x+height*.22*tier,y+4-height*(tier-.52))],fill=ink)
        yy=371
        for x in range(-30,W,105):
            rect((x,yy,x+10,H),fill=(27,37,43))
            line((x,yy,x+105,yy+130),fill=ink,width=6)
            line((x+105,yy,x,yy+130),fill=ink,width=6)
        rect((0,yy-7,W,yy+6), fill=(35,38,44))
        x=130+r*95
        for c in range(4):
            xx=x+c*129
            rect((xx,yy-42,xx+122,yy-9),fill=(75,57,50))
            rect((xx-2,yy-45,xx+124,yy-41),fill=ink)
            for n in range(8):rect((xx+8+n*14,yy-36,xx+16+n*14,yy-23),fill=(222,179,110))
            for n in (16,98):circle((xx+n-6,yy-14,xx+n+6,yy-2),fill=ink)
        ex=x+520
        rect((ex,yy-48,ex+34,yy-10),fill=ink);rect((ex+32,yy-34,ex+92,yy-10),fill=ink)
        rect((ex+75,yy-55,ex+83,yy-34),fill=ink)
    else:
        ink=(32,56,51)
        poly([(0,388),(W,367),(W,H),(0,H)],fill=ink)
        for x in range(-120,W+100,142):
            pts=[(x-65,440),(x-65,245),(x-33,161),(x,131),(x+32,161),(x+65,245),(x+65,440)]
            d.line(pts,fill=(48,74,67),width=7)
            for yy in [203,248,317,384]:line((x-55,yy,x+55,yy),fill=(76,95,82),width=3)
        for i in range(190):
            x=rng.randrange(W);bottom=rng.randint(427,575);top=bottom-rng.randint(60,177);width=rng.randrange(8,31)
            col=rng.choice([(40,70,57),(51,81,61),(64,90,66),(32,60,52)])
            line((x,bottom,x+width,top),fill=col,width=3)
            for j in range(4):
                y=top+18*j+15
                for side in [-1,1]:
                    poly([(x+width-j*3,y),(x+width-j*3+side*width,y-25),(x+width-j*3+side*width*.6,y-2)],fill=col)
    a=np.asarray(im).astype(float);v,u=np.ogrid[-1:1:H*1j,-1:1:W*1j]
    a*=np.clip(1-.105*(u*u+v*v),0,1)[:,:,None]
    a+=np.random.default_rng(seed).normal(0,3.0,(H,W,1))
    Image.fromarray(np.uint8(np.clip(a,0,255))).save(OUT/f'{kind}-{r}.jpg',quality=88,optimize=True)
for kind in ('ferry','mail','glass'):
    for r in range(3): render(kind,r)
