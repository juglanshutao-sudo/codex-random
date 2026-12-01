"""Original linocut-inspired panorama: tidal inlet, rail viaduct and signal house."""
import math
import random
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PW, PH, QUAY = 1320, 580, 350
GRADES = (
    ((38, 71, 96), (164, 157, 152), (251, 173, 113), (38, 77, 84)),
    ((24, 42, 68), (92, 104, 122), (220, 134, 100), (25, 53, 69)),
    ((55, 90, 105), (173, 183, 171), (251, 208, 153), (62, 102, 100)),
)


def blend(a, b, t):
    return tuple(round(x + (y-x)*t) for x,y in zip(a,b))


def skyline(draw, rng, baseline, altitude, fill, windows):
    x = -15
    while x < PW+5:
        w = rng.randint(10, 43)
        h = rng.randint(8, altitude) + int(altitude*.34*(.5+.5*math.sin(x*.016))**2)
        y = baseline-h
        draw.rectangle((x,y,x+w,baseline),fill)
        if w > 20:
            draw.rectangle((x+3,y-4,x+w-8,y),fill)
            if rng.random() < .28:
                draw.line((x+w//2,y-2,x+w//2,y-rng.randint(8,20)),fill,1)
        for xx in range(x+4,x+w-2,6):
            for yy in range(y+4,baseline-4,7):
                if rng.random()<.32:
                    draw.line((xx,yy,xx+2,yy),windows,1)
        x += w+rng.randint(1,7)


def signal_house(draw, body, light):
    # A maritime clockhouse supports the signal lantern above the concourse.
    x = 802
    draw.rectangle((x-29,169,x+29,343),body)
    draw.polygon([(x-36,172),(x+36,172),(x+29,162),(x-29,162)],fill=body)
    draw.rectangle((x-20,135,x+20,165),body)
    draw.rectangle((x-26,133,x+26,139),body)
    draw.polygon([(x-23,132),(x,115),(x+23,132)],body)
    draw.line((x,115,x,91),body,2)
    draw.polygon([(x+1,94),(x+20,98),(x+1,102)],blend(body,light,.46))
    for xx in (x-14,x-4,x+6):
        draw.rectangle((xx,141,xx+7,157),light)
    draw.ellipse((x-16,183,x+16,215),blend(body,light,.75))
    draw.ellipse((x-13,186,x+13,212),light)
    draw.line((x,199,x-6,193),body,2)
    draw.line((x,199,x+2,190),body,2)
    for xx in (x-21,x-12,x+8,x+17):
        draw.rectangle((xx,231,xx+4,286),blend(body,light,.21))
    for yy in (224,295,298):
        draw.line((x-29,yy,x+29,yy),blend(body,light,.35),1)


def cranes(draw, x, y, c):
    for offset, h in [(0,70),(78,51)]:
        a=x+offset; top=y-h
        draw.line((a-5,y,a,top,a+5,y),c,3)
        draw.line((a-38,top+14,a+53,top-14,a+55,top-8,a-37,top+20,a-38,top+14),c,2)
        draw.line((a-30,top+12,a-2,top-12,a+37,top-9),c,1)
        draw.line((a+46,top-8,a+46,top+22),c,1)
        draw.rectangle((a-6,top-5,a+5,top+8),c)


@lru_cache(maxsize=3)
def panorama(shot):
    rng = random.Random(497)
    sky, mist, horizon, sea = GRADES[shot]
    # Low-frequency cloud density + fine pigment grain, fixed in world coordinates.
    nr = np.random.default_rng(732)
    cloud = Image.fromarray(nr.integers(0,255,(24,38),dtype=np.uint8)).resize((PW,PH),Image.Resampling.BICUBIC)
    yy,xx = np.mgrid[:PH,:PW]
    haze = np.exp(-((xx-790)/400)**2-((yy-253)/107)**2)
    base = np.stack([np.interp(np.arange(PH),[0,220,QUAY,PH-1],
                    [sky[i],mist[i],horizon[i],sea[i]]) for i in range(3)],axis=-1)[:,None,:]
    buf = base + haze[:,:,None]*np.array([25,13,0]) + (np.asarray(cloud).astype(float)[:,:,None]-127)*.14
    im = Image.fromarray(np.clip(buf,0,255).astype('uint8'))
    d = ImageDraw.Draw(im)
    # A low sun pales the drifting cloud strips.
    sx,sy=(618,215)
    sc = blend(mist,horizon,.67)
    d.ellipse((sx-18,sy-18,sx+18,sy+18),blend(sc,(255,226,167),.69))
    for _ in range(64):
        x=rng.randrange(PW); y=rng.randrange(62,264); w=rng.randint(27,150)
        c=blend(tuple(im.getpixel((x,y))),mist,.29)
        d.polygon([(x,y),(x+w//2,y-2),(x+w,y),(x+w//3,y+2)],c)
    for _ in range(9):
        x=rng.randint(375,680); y=rng.randint(120,174); w=rng.randint(3,6)
        d.line([(x-w,y-1),(x-1,y),(x,y+2),(x+2,y),(x+w,y-1)],blend(mist,sky,.48),1)
    skyline(d,rng,315,69,blend(sky,mist,.46),blend(mist,horizon,.27))
    skyline(d,rng,331,48,blend(sky,mist,.26),blend(sky,horizon,.6))
    cranes(d,488,329,blend(sky,mist,.12))
    cranes(d,1107,333,blend(sky,mist,.17))
    body=blend(sky,(13,31,45),.62)
    light=blend(horizon,(255,199,118),.62)
    signal_house(d,body,light)
    # Brick concourse and its glazed, stepped roof.
    d.rectangle((735,285,1037,345),body)
    for x in range(854,1040,28):
        d.polygon([(x-10,286),(x+14,273),(x+16,286)],body)
    for x in range(746,1034,18):
        d.rounded_rectangle((x,301,x+10,325),radius=4,fill=blend(light,body,.29))
        d.line((x+5,300,x+5,326),body)
    # Viaduct arches frame a view of the more distant shore.
    stone=blend(body,sea,.33)
    for x in range(-40,PW,92):
        d.polygon([(x,305),(x+92,305),(x+92,350),(x+78,350),(x+75,329),
                   (x+68,320),(x+55,315),(x+36,315),(x+24,320),(x+17,329),(x+14,350),(x,350)],stone)
    d.rectangle((0,296,PW,306),stone)
    d.line((0,296,PW,296),blend(mist,body,.35),2)
    for x in range(8,PW,89):
        d.line((x,295,x,257,x+10,253),stone,2)
        d.line((x+6,254,x+11,254),light,2)
    # Reflect the actual built shoreline, with lateral surface shear and tide marks.
    arr=np.array(im)
    rows=np.arange(PH-QUAY)[:,None]
    src_y=np.clip(QUAY-1-(rows*.81).astype(int),0,QUAY-1)
    rip=(np.sin(rows*.23)*2+np.sin(rows*.055)*4+nr.normal(0,.8+rows*.019,rows.shape)).astype(int)
    src_x=(np.arange(PW)[None,:]+rip)%PW
    ref=arr[src_y,src_x]
    depth=rows[:,:,None]/(PH-QUAY)
    arr[QUAY:]=np.clip(ref*(.64-.25*depth)+np.array(sea)*(.36+.25*depth),0,255).astype('uint8')
    im=Image.fromarray(arr); d=ImageDraw.Draw(im)
    for _ in range(2400):
        x=rng.randint(0,PW-1); y=rng.randint(QUAY,PH-1); width=rng.randint(3,22)
        old=im.getpixel((x,y))
        c=blend(old, light if rng.random()<.32 else sea, rng.uniform(.13,.38))
        d.line((x,y,x+width,y),c,1)
    # A small moored ferry gives the inlet a human scale.
    for x,y,k in ((361,376,1),(1031,362,.58)):
        def pt(dx,dy): return (int(x+dx*k),int(y+dy*k))
        d.polygon([pt(-57,0),pt(55,0),pt(44,12),pt(-43,12)],body)
        d.polygon([pt(-41,-2),pt(-31,-11),pt(28,-11),pt(39,-2)],blend(mist,light,.44))
        d.rectangle((*pt(-15,-18),*pt(15,-10)),body)
        for wx in range(-25,26,7): d.line((*pt(wx,-6),*pt(wx+3,-6)),body,2)
        d.line((*pt(-7,-18),*pt(-7,-31)),body,1)
    return im


def world(shot, frame):
    plate = panorama(shot)
    # Weather changes the composition at each cut, with a small camera drift.
    if shot==0:
        left,top,width=85+frame*.10,25,1056
    elif shot==1:
        left,top,width=423+(frame-72)*.27,90,688
    else:
        left,top,width=135-(frame-174)*.18,38,1140
    height=width*360/800
    im=plate.crop((int(left),int(top),int(left+width),int(top+height))).resize((800,360),Image.Resampling.LANCZOS)
    # A three-car electric train crosses on the same clock as the moving drops.
    sx=800/width
    d=ImageDraw.Draw(im)
    def pt(x,y): return round((x-left)*sx),round((y-top)*sx)
    lead=-92+frame*5.9
    for offset in (0,-82,-164):
        x=lead+offset
        if x<left-100 or x>left+width+100: continue
        d.rounded_rectangle((*pt(x,279),*pt(x+78,294)),radius=max(1,round(4*sx)),fill=(67,65,67))
        d.line((*pt(x+3,280),*pt(x+74,280)),(179,152,119),max(1,round(2*sx)))
        for w in range(7,74,9):
            d.rectangle((*pt(x+w,284),*pt(x+w+5,288)),(248,190,115))
        d.line((*pt(x+2,291),*pt(x+76,291)),(199,114,78),max(1,round(2*sx)))
    return im
