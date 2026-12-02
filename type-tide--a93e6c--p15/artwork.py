"""Hand-scored moving woodcut for Salt in the Teeth. Coordinates in camera pixels."""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
SCORE = json.loads((ROOT / "score.json").read_text())
W, H = SCORE["frame_size"]
FPS = SCORE["fps"]
SHOTS = SCORE["shots"]
STARTS = np.r_[0., np.cumsum([s["duration"] for s in SHOTS])]
PAPER, INK, RUST, SALT = (236, 225, 198), (24, 49, 56), (174, 70, 42), (245, 237, 211)
BLUE, GLASS, DUST = (47, 80, 85), (101, 144, 139), (181, 170, 141)
X = np.arange(-12, W + 13, 4, dtype=float)
RNG = np.random.default_rng(SCORE["seed"])
GRAIN = RNG.normal(0, 2.25, (H, W)).astype(np.int16)
FIBRES = RNG.normal(126, 33, (60, 72)).clip(0, 255).astype('uint8')
FIBRES = (np.asarray(Image.fromarray(FIBRES).resize((W,H), Image.Resampling.BICUBIC)).astype(float)-126)*.105
GRAIN += FIBRES.astype(np.int16)
CRYSTALS = [(float(RNG.uniform(-1, 1)),float(RNG.uniform(-1, 1)),float(RNG.uniform(1.5, 7)),float(RNG.uniform(0, 6.28))) for _ in range(260)]

def smooth(value):
    q = max(0., min(1., float(value)))
    return q*q*(3-2*q)

def mix(a, b, n):
    return tuple(round(p+(q-p)*n) for p,q in zip(a,b))

@lru_cache(maxsize=24)
def ground(color):
    rgb = np.clip(np.array(color)[None,None,:] + GRAIN[:,:,None], 0, 255)
    return Image.fromarray(rgb.astype("uint8"))

@lru_cache(maxsize=48)
def font(size):
    return ImageFont.truetype(str(ROOT/"assets/SaltStudySerif.otf"), size)

@lru_cache(maxsize=16)
def type_mask(text, size):
    box = font(size).getbbox(text, anchor="lt")
    mask = Image.new("L", (box[2]-box[0]+4, box[3]-box[1]+4))
    ImageDraw.Draw(mask).text((2-box[0],2-box[1]),text,font=font(size),anchor="lt", fill=255)
    return mask

# Flood the first connected component touched from the top. Growing the selection
# one pixel keeps the original antialias fringe while excluding the nearby left stem.
@lru_cache(maxsize=4)
def door(size):
    mask = type_mask("门",size)
    binary = mask.point([0]*64+[255]*192)
    yy, xx = np.where(np.asarray(binary)>0)
    ImageDraw.floodfill(binary,(int(xx[0]),int(yy[0])),128)
    selection = binary.point([255 if i==128 else 0 for i in range(256)]).filter(ImageFilter.MaxFilter(3))
    point = ImageChops.multiply(mask, selection)
    bbox = point.getbbox()
    return ImageChops.subtract(mask,point), point.crop(bbox), bbox[:2]

def print_mask(im, mask, x, y, color):
    im.paste(color,(round(x),round(y)),mask)

def polyline(draw, xx, yy, color, thickness=1):
    draw.line(list(zip(xx.tolist(),yy.tolist())),fill=color,width=thickness)

def surface(xs, t):
    """A spatially unequal fold, strongest at the door and nearly flat at the sill."""
    return (9*np.sin(xs/117-t*.66) + 5*np.sin(xs/68+t*.43)
            + 13*np.sin(xs/215-t*.59) + 3*np.sin(xs/32+t*.48))

def sea(im, level, t, fill, line, depth=1.0, reverse=False):
    d = ImageDraw.Draw(im)
    edge = level + surface(X,t)*depth
    far_y = -2 if reverse else H+2
    d.polygon(list(zip(X.tolist(),edge.tolist()))+[(W+12,far_y),(-12,far_y)],fill=fill)
    direction = -1 if reverse else 1
    for i in range(0,48):
        spacing = i*4.8 + i*i*.09
        row = level+direction*spacing + surface(X, t+i*.043)*depth
        row += 3*np.sin(X/80+t*.72+i*.63)*min(1,i/6)
        if row.min() > H+4 or row.max() < -4:
            continue
        color=mix(fill, line, .3+.47*(.5+.5*math.cos(i*.68)))
        polyline(d,X,row,color, 2 if i%8==0 else 1)

def copper_dot(im, center, size, angle=0, color=RUST, rim=False):
    dot=door(340)[1]
    s=size/dot.width
    m=dot.resize((max(1,round(size)),max(1,round(dot.height*s))),Image.Resampling.LANCZOS)
    if abs(angle)>.1:
        m=m.rotate(angle,Image.Resampling.BICUBIC,expand=True)
    left = center[0]-m.width/2
    top = center[1]-m.height/2
    if rim:
        margin = 4
        border = Image.new("L", (m.width+margin*2, m.height+margin*2))
        border.paste(m,(margin,margin))
        print_mask(im,border.filter(ImageFilter.MaxFilter(7)),left-margin,top-margin,INK)
    print_mask(im,m,left,top,color)

def caption(im, idx, p, x, y, color, accent, size=42):
    """Come to rest, one Chinese character at a time; Latin lines follow the caesura."""
    s=SHOTS[idx]
    d=ImageDraw.Draw(im)
    d.line((x,y-19,x+27,y-19),fill=accent,width=2)
    for i,line in enumerate(s["verse"]):
        for j,ch in enumerate(line):
            q=smooth((p-.16-i*.17-j*.05)/.7)
            if q > 0:
                xx=x+j*(size+1)
                bearing=font(size).getbbox(ch,anchor="ls")[1]-font(size).getbbox("门",anchor="ls")[1]
                yy=y+i*(size+9)+bearing+(1-q)*12
                mask=type_mask(ch,size)
                if q<.997:
                    mask=mask.point([round(n*q) for n in range(256)])
                print_mask(im,mask,xx,yy,color)
    q=smooth((p-.75)/.55)
    if q:
        for i,line in enumerate(s["translation"]):
            y_en=y+2*(size+8)+11+i*25
            mask=type_mask(line,20)
            if q<.997:
                mask=mask.point([round(n*q) for n in range(256)])
            print_mask(im,mask,x,y_en,color)

def sill(t):
    im=ground(PAPER).copy()
    d=ImageDraw.Draw(im)
    # Door jambs on a broad sill; offset impressions give the cut block physical depth.
    body, dot, delta=door(340)
    x,y=535,52
    print_mask(im,body,x+3,y+4,(192,182,150))
    print_mask(im,body,x,y,INK)
    print_mask(im,dot,x+delta[0],y+delta[1],RUST)
    for i in range(9):
        yy=382+i*2
        d.line((435+i*3,yy,922-i*4,yy),fill=mix(DUST, INK, i/15),width=1)
    sea(im, 498-61*smooth(t/5), t, BLUE, (173,192,174),.76)
    d.text((63,37),"齿间盐   /   Salt in the Teeth",font=font(17),fill=BLUE,anchor="lt")
    caption(im,0,t,65,146,INK,RUST)
    return im

def mouth(t):
    im=ground(INK).copy()
    body, dot, delta=door(340)
    x,y=535,52
    # Offset impressions refract horizontally by band; the dot keeps a clean silhouette.
    for y0 in range(0,body.height,9):
        cut=body.crop((0,y0,body.width,min(y0+9,body.height)))
        bend=round(8*math.sin(y0/42+t*1.4)+3*math.sin(y0/15-t))
        print_mask(im,cut,x+bend+7,y+y0+4,BLUE)
        print_mask(im,cut,x+bend,y+y0,mix(GLASS,PAPER,.60))
    print_mask(im,dot,x+delta[0],y+delta[1],(225,130,89))
    level=388-175*smooth(t/3.9)
    # A narrow mouth surrounds the glyph. A different ink below the surface redraws
    # its submerged strokes in close hatching, as if inside the paper.
    water=im.copy()
    sea(water,level,t,(33,64,70),GLASS,.95)
    for y0 in range(0,body.height,5):
        yy=y+y0
        if yy<level+32:
            continue
        band=body.crop((0,y0,body.width,min(y0+3,body.height)))
        drift=13*math.sin(y0/20+t*1.7)
        print_mask(water,band,x+drift,yy,(151,169,151))
    caption(water,1,t,65,70,SALT,(225,130,89))
    return water

def ebb(t):
    im=ground(PAPER).copy()
    x,y=526,43
    body,_,_=door(340)
    for i in range(6):
        edge=ImageChops.subtract(body.filter(ImageFilter.MaxFilter(3)),body)
        print_mask(im,edge,x+i*3,y+i*2,mix(PAPER,BLUE,.16+.075*i))
    level=115+290*smooth(t/3.5)
    sea(im,level,t,(57,85,86),(188,184,147),.65)
    start=(631,80)
    q=smooth((t-.38)/3.2)
    center=(start[0]+80*math.sin(q*math.pi)-34*q,start[1]+282*q)
    copper_dot(im,center,62-32*q,-46*q, RUST)
    caption(im,2,t,64,80,INK,RUST,43)
    return im

def key_shape():
    """Original warded-key silhouette. The third cut is the resting place of the dot."""
    mask=Image.new("L",(800,240));d=ImageDraw.Draw(mask)
    d.ellipse((23,26,224,222),fill=255)
    d.ellipse((66,66,186,182),fill=0)
    d.rounded_rectangle((183,97,752,133),radius=12,fill=255)
    d.polygon([(481,126),(481,170),(518,170),(518,150),(545,150),(545,186),
        (577,186),(577,154),(611,154),(611,180),(648,180),(648,147),
        (685,147),(685,163),(720,163),(720,126)],fill=255)
    for x in [222,236,248]:
        d.rounded_rectangle((x,90,x+7,142), radius=3,fill=255)
    return mask

KEY=key_shape()
KEY_OUT=ImageChops.subtract(KEY.filter(ImageFilter.MaxFilter(5)),KEY)

def teeth(t):
    im=ground(INK).copy()
    # Horizontal striations are cut by the key mask itself. Rotate neither the film
    # nor the spectator's reading line; only the engraved pattern creeps through.
    x,y=113,252
    print_mask(im,KEY_OUT,x+1,y+3,BLUE)
    print_mask(im,KEY,x,y,(167,113,75))
    d=ImageDraw.Draw(im)
    local=Image.new("L",KEY.size)
    dl=ImageDraw.Draw(local)
    for n in range(65):
        xx=np.arange(0,KEY.width+5,5,dtype=float)
        yy=3.9*n+2.5*np.sin(xx/52+t*.42+n*.08)+1.4*np.sin(xx/14+n*.31)
        polyline(dl,xx,yy,225 if n%4 else 100,2 if n%7==0 else 1)
    print_mask(im,ImageChops.multiply(local,KEY),x,y,(58,66,62))
    q=smooth((t-.2)/2.8)
    copper_dot(im,(598+102*q,361+60*q),30-2*q,-46+12*q,(255,173,105),rim=True)
    # Move a fine contour across the empty cut, registering the material change.
    for i in range(4):
        xx=np.arange(600,792,3,dtype=float)
        yy=468+i*5+3*np.sin(xx/32+t*.5+i*.3)
        polyline(d,xx,yy,mix(INK,GLASS,.25-i*.04),1)
    caption(im,3,t,68,48,SALT,(234,167,107),39)
    return im

def salt(t):
    im=ground((30,48,46)).copy()
    d=ImageDraw.Draw(im)
    m=type_mask("盐",263)
    x,y=548,125
    # The impression held by the key rises into the bottom horizontal of 盐.
    # Touch comes before lettering: at rest only the moving stroke is on screen.
    travel=smooth((t-.28)/1.38)
    seed_x=700-9*travel+11*math.sin(travel*math.pi)
    seed_y=421-68*travel
    settle=smooth((t-1.62)/1.38)
    tone=mix((255,173,105),SALT,smooth((t-.66)/1.42))

    # The narrow trail records the path taken by the very same point. Facets catch
    # light from the travelling tip, then still hold the impression after it arrives.
    for j in range(23):
        step=j/22
        if step+.035>travel:
            continue
        cx=700-9*step+11*math.sin(step*math.pi)
        cy=421-68*step
        rad=2.3+2.4*math.sin(j*2.33)**2
        cx+=math.sin(1.9*j)*4
        d.polygon([(cx,cy-rad),(cx+rad,cy),(cx,cy+rad),(cx-rad,cy)],
                  fill=mix((122,106,79),SALT,.21+.48*step))

    # These radial salt cuts begin in the lowest horizontal, at the point of touch.
    # Before contact there is no floating crossbar or separate pool of white particles.
    rows,cols=np.indices((m.height,m.width))
    dist=np.hypot((cols-(691-x))*.97,(rows-(353-y))*.84)
    growth=smooth((t-1.60)/2.15)
    reveal=np.clip((276*growth-dist)/7,0,1)
    cuts=((cols+2*rows)//8%2)*42+((2*cols-rows)//15%2)*19+192
    engraved=Image.fromarray((np.asarray(m)*reveal*cuts/255).astype("uint8"))
    print_mask(im,engraved,x,y,SALT)

    # A tapered salt crust follows under the baseline; its longest branch is the
    # trail left by the original drop. Distance orders the facets out from contact.
    for dx,dy,r,a in CRYSTALS:
        if dx*dx+dy*dy>1 or abs(dx)*.72+abs(dy)*.28>settle:
            continue
        cx=691+dx*135
        cy=357+abs(dy)*21+5*math.sin(dx*7)+9*(1-abs(dx))
        sz=r*(.35+.48*settle)
        vertices=[(cx+sz*math.cos(a+k*math.pi/2),cy+sz*math.sin(a+k*math.pi/2)) for k in range(4)]
        d.polygon(vertices,fill=mix(BLUE,SALT,.23+.55*r/7))
        if r>4:
            d.line(vertices[:3],fill=SALT,width=1)
    copper_dot(im,(seed_x,seed_y),28-10*settle,-34+15*travel,tone,rim=travel<.92)
    caption(im,4,t,67,138,SALT,(217,155,110))
    return im

PLATES = [sill,mouth,ebb,teeth,salt]

def render(sec):
    if not (0 <= sec < STARTS[-1]):
        raise ValueError(f"time must be in [0, {STARTS[-1]:g})")
    i=min(len(SHOTS)-1,int(np.searchsorted(STARTS,sec,side="right")-1))
    p=sec-STARTS[i]
    current=PLATES[i](p)
    remaining=SHOTS[i]["duration"]-p
    wipe=SCORE["wipe_seconds"]
    if i+1<len(SHOTS) and remaining<wipe:
        # Wipe between scenes through a continuous travelling shoreline. Its endpoints
        # cover the entire camera, so no full-screen flash lands on the cut.
        q=smooth(1-remaining/wipe)
        nxt=PLATES[i+1](0)
        xx=np.arange(W)
        surface_y=H+90-(H+180)*q+surface(xx,sec)*.75
        alpha=np.clip((np.arange(H)[:,None]-surface_y[None,:])/7,0,1)
        return Image.composite(nxt,current,Image.fromarray((255*alpha).astype("uint8")))
    return current
