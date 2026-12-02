"""Original multilayer ink illustrations for Under One Red Roof. Coordinates are in camera pixels."""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from motion import flight_phase, roof_dip

W, H = 800, 450
INK = '#252e35'
SEASONS = {
    # high sky, low sky, far ridge, near ridge, river, shore, reeds, sun
    'spring': ('#899fa4','#e6d9bd','#9ea9a3','#718c8a','#b2c3b6','#536b65','#354e4c','#f4dab1'),
    'summer': ('#74999a','#ece3ba','#a6ac91','#768f75','#a8b79a','#536d50','#344b40','#f5dba2'),
    'autumn': ('#d99470','#f3cea0','#bd9581','#a07966','#ccaa86','#896e55','#543f39','#edc688'),
    'winter': ('#8e9aaf','#d8d9db','#a7b1bd','#8497a7','#b8c8cc','#9eacb3','#465967','#e7dfcc'),
}


def rgb(color):
    return tuple(bytes.fromhex(color.strip('#')))


def mix(a, b, k):
    return tuple(round(x+(y-x)*k) for x,y in zip(a,b))


def ease(x):
    x = max(0, min(1, x))
    return x*x*(3-2*x)


def bez(a, b, c, n=10):
    return [tuple((1-t)**2*x+2*(1-t)*t*y+t*t*z for x,y,z in zip(a,b,c))
            for t in np.linspace(0,1,n)]


def ridge(x, seed, amp=1):
    return amp*(math.sin(x*.009+seed)*13 + math.sin(x*.024+seed*4)*6
                + math.sin(x*.041+seed)*2 + math.sin(x*.21)*.65)


@lru_cache(maxsize=8)
def paper(season):
    """Fixed engraving tooth and subtle edge falloff; stationary so the print does not boil."""
    rng = np.random.default_rng(61)
    y,x = np.ogrid[:H,:W]
    tooth = rng.normal(0, 3.1, (H,W)) - 2*((x-400)/400)**2 - 2*((y-225)/225)**2
    return Image.fromarray(np.uint8(np.clip(128+tooth,0,255))).convert('RGB')


@lru_cache(maxsize=16)
def plates(season, horizon):
    sky1,sky2,far,near,water,shore,reeds,sun = map(rgb, SEASONS[season])
    rng = random.Random(80)
    width = 1080
    bg = Image.new('RGB',(width,H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        d.line((0,y,width,y),fill=mix(sky1,sky2,min(1,y/(horizon+10))))
    sx = {'spring':650,'summer':658,'autumn':625,'winter':572}[season]
    sy = horizon - {'spring':92,'summer':98,'autumn':94,'winter':78}[season]
    r = 34 if season != 'winter' else 27
    d.ellipse((sx-r,sy-r,sx+r,sy+r),fill=mix(sun,sky2,.17))
    for _ in range(360):
        x,y = rng.randint(-100,width),rng.randint(0,horizon)
        c = mix(mix(sky1,sky2,min(1,y/horizon)),sky2,.3)
        d.line((x,y,x+rng.randint(5,90),y+rng.choice([-1,0,0,1])),fill=c)
    for j in range(3):
        c = mix(sky2,far,.42+j*.25)
        points = [(x, horizon-47+j*17+ridge(x,2+j,1.1)) for x in range(0,width+2,2)]
        d.polygon([(0,H),*points,(width,H)],fill=c)
        for _ in range(200):
            x = rng.randrange(width)
            y = points[x//2][1]+rng.randint(2,12)
            d.line((x,y,x+9,y-2),fill=mix(c,sky2,.21))
    # Second cel: shoreline, cottages, reflections and island trees.
    mid = Image.new('RGBA',(width,H))
    d = ImageDraw.Draw(mid)
    d.rectangle((0,horizon+18,width,H),fill=water)
    for x in range(0,width+10,3):
        y = horizon+ridge(x,4,.28)
        crown = 4+abs(ridge(x,8,.48))
        d.ellipse((x-8,y-2-crown,x+8,y+7),fill=near)
        d.line((x,y+2,x,y+19),fill=near,width=4)
        if x%9==0:
            d.line((x-3,y-1,x-1,y-3),fill=mix(near,far,.48))
    for x in (180,204,225,544,568,598,618,642,825,842):
        y = horizon+4
        d.rectangle((x,y-10,x+17,y+2),fill=mix(sky2,far,.47))
        d.polygon([(x-3,y-9),(x+4,y-16),(x+14,y-15),(x+21,y-9)],fill=mix(near,reeds,.47))
        d.rectangle((x+11,y-5,x+14,y+2),fill=near)
    for _ in range(880):
        x,y = rng.randrange(width),rng.randint(horizon+20,H)
        d.line((x,y,x+rng.randint(2,34),y),fill=mix(water,sky2,rng.uniform(.12,.62)),width=rng.choice([1,1,2]))
    # Near cel: sharply profiled rolling towpath and sparse dry-brush grass.
    land = Image.new('RGBA',(width,H))
    d = ImageDraw.Draw(land)
    ground = H-65
    points = [(x,ground+ridge(x,3,.64)) for x in range(0,width+2,2)]
    d.polygon([(0,H),*points,(width,H)],fill=shore)
    for _ in range(1100):
        x = rng.randrange(width)
        y = points[x//2][1]+rng.randint(-2,60)
        l = rng.randint(2,12)
        d.line((x,y,x+l,y-rng.randrange(0,3)),fill=mix(shore,reeds,rng.uniform(.18,.6)))
    return bg, mid, land


def willow(d, season, x, y, scale, seed):
    """A forked riverside willow. Thin hanging sprays follow the heavier limbs."""
    rng = random.Random(seed)
    ink = rgb(SEASONS[season][6])
    pale = mix(ink,rgb(SEASONS[season][3]),.43)
    def point(a,b):
        return x+a*scale, y+b*scale
    def limb(points,w,color):
        d.line([point(a,b) for a,b in points],fill=color,width=max(1,int(w*scale)),joint='curve')
    d.polygon([point(a,b) for a,b in [(-23,3),(-13,-24),(-8,-92),(4,-137),(11,-135),(4,-86),(6,-27),(21,2)]],fill=ink)
    for i in range(15):
        angle = rng.uniform(-2.85,-.35)
        length = rng.uniform(52,118)
        ax,ay = rng.uniform(-2,7),rng.uniform(-125,-91)
        bx,by = ax+math.cos(angle)*length,ay+math.sin(angle)*length
        curve = bez((ax,ay),(bx*.49,by-12),(bx,by))
        limb(curve,rng.uniform(2,6),ink)
        for j in range(4):
            ax2,ay2 = curve[-1-j]
            ex = ax2+rng.uniform(-32,32)
            ey = ay2+rng.uniform(-31,-10)
            limb([(ax2,ay2),(ex,ey)],1.3,ink)
            if season == 'spring':
                # Catkins sit on the twig itself, leaving open sky between the buds.
                for q in (.48,.8,.98):
                    px,py = point(ax2+q*(ex-ax2),ay2+q*(ey-ay2))
                    d.ellipse((px-2*scale,py-4*scale,px+2*scale,py+scale),
                              fill='#d7c9a6')
                continue
            if season == 'winter':
                continue
            if season == 'summer':
                # Torn, pendant clumps have a scalloped crown and tapered willow tips.
                radius = rng.uniform(14,26)
                blade = [(ex-radius,ey),(ex-radius*.82,ey-radius*.37),
                         (ex-radius*.48,ey-radius*.57),(ex-radius*.12,ey-radius*.71),
                         (ex+radius*.39,ey-radius*.66),(ex+radius*.81,ey-radius*.41),
                         (ex+radius,ey-radius*.13),(ex+radius*.71,ey+radius*.57),
                         (ex+radius*.48,ey+radius*.27),(ex+radius*.23,ey+radius*.94),
                         (ex+radius*.1,ey+radius*.47),(ex-radius*.28,ey+radius*1.17),
                         (ex-radius*.38,ey+radius*.49),(ex-radius*.8,ey+radius*.79)]
                d.polygon([point(a,b) for a,b in blade],fill=mix(ink,pale,rng.uniform(.16,.88)))
                for frac in (-.58,-.22,.05,.46):
                    xx=ex+frac*radius
                    limb([(xx,ey-radius*.12),(xx-2,ey+radius*.3)],1,pale)
            hang = rng.uniform(42,96)
            strand = bez((ex,ey),(ex-5,ey+hang*.45),(ex-18,ey+hang))
            limb(strand,1,pale)
            for q,(xx,yy) in enumerate(strand[:-1]):
                dx = rng.uniform(1,4) * (1 if q%2 else -1)
                d.polygon([point(xx,yy),point(xx+dx,yy+5),point(xx+dx-1,yy+9)],fill=pale)
    for i in range(7):
        a = rng.uniform(-6,5)
        limb([(a,-18),(a+2,-47),(a+2,-81)],1,pale)


def rib_dip(u,dip):
    # Weight acts locally at the landing rib (77–82% of canopy half-span).
    return dip*math.exp(-((u-.79)/.24)**2)


def canopy_y(tip, radius, u, dip=0):
    return tip + radius*.43*(1-math.sqrt(max(0,1-u*u))) + abs(u)*radius*.028 + rib_dip(u,dip)


def umbrella(d, cx, tip, radius, dip=0):
    """Red oilpaper canopy viewed in profile. Every rib ends at a scallop cusp."""
    h = radius*.43
    def upper(u):
        return canopy_y(tip,radius,u,dip)
    us = [-1,-.82,-.51,-.14,.21,.55,.83,1]
    cols = ['#9b4235','#b95740','#c76849','#d68158','#c76d4c','#b95e42','#a64d38']
    for j,(ul,ur,col) in enumerate(zip(us,us[1:],cols)):
        top = [(cx+radius*u,upper(u)) for u in np.linspace(ul,ur,16)]
        yl = tip+h+radius*.028+((1-abs(ul))*.02*radius)+rib_dip(ul,dip)
        yr = tip+h+radius*.028+((1-abs(ur))*.02*radius)+rib_dip(ur,dip)
        left = (cx+radius*ul,yl)
        right = (cx+radius*ur,yr)
        bottom = bez(right,((right[0]+left[0])/2, min(yl,yr)-radius*.078),left)
        d.polygon([*top,*bottom],fill=col)
        d.line(bottom,fill='#72392f',width=max(1,round(radius*.009)))
    for i,u in enumerate(us[1:-1]):
        edge = (cx+radius*u,tip+h+radius*.028+(1-abs(u))*.02*radius+rib_dip(u,dip))
        pts = bez((cx,tip+1),(cx+radius*u*.77,tip+radius*.07),edge,23)
        d.line(pts,fill='#8b493a',width=max(1,round(radius*.006)))
        for t in (.59,.65,.71):
            a,b = pts[round(t*22)]
            d.line((a-1,b,a+1,b+2),fill='#ecc098',width=max(1,round(radius*.008)))
    d.line(bez((cx-radius,upper(-1)),(cx-radius*.9,upper(-.9)),(cx-radius*.85,upper(-.85))),fill='#793d31')
    d.line((cx,tip+2,cx,tip-radius*.038), fill=INK,width=max(2,round(radius*.015)))
    d.ellipse((cx-radius*.023,tip-1,cx+radius*.023,tip+radius*.011),fill='#854735')
    return tip+h+radius*.028


def bird(d,x,y,s,flap=0,face=1,flying=False):
    """Foot-registered bird with split tail, ochre breast and a pale wingbar."""
    def p(a,b): return (x+face*a*s,y+b*s)
    def poly(points,c): d.polygon([p(a,b) for a,b in points],fill=c)
    if not flying:
        for xx in (-6,5):
            d.line([p(xx,-8),p(xx+1,0),p(xx+6,1.4)],fill='#443b34',width=max(1,round(s*1.4)))
    poly([(-10,-19),(-40,-25),(-31,-16),(-39,-15),(-15,-9)],'#3c4340')
    poly([(-26,-20),(-13,-24),(0,-26),(6,-34),(15,-37),(23,-34),(25,-29),(22,-23),(17,-15),(8,-8),(-3,-6),(-14,-10)],'#484d48')
    poly([(-9,-14),(2,-21),(8,-29),(19,-29),(22,-25),(17,-15),(8,-8),(-3,-7),(-12,-10)],'#dd9e48')
    poly([(19,-29),(23,-30),(34,-28),(22,-26)],'#383b37')
    poly([(6,-32),(12,-34),(18,-34),(21,-32),(16,-32),(12,-31)],'#ede2c5')
    x0,y0=p(18,-31)
    d.ellipse((x0-1.6*s,y0-1.6*s,x0+1.6*s,y0+1.6*s),fill='#222927')
    if flying:
        poly([(2,-21),(-7,-22+flap*30),(-30,-26+flap*46),(-19,-15+flap*20),(-33,-21+flap*37),(-18,-14+flap*13),(-29,-15+flap*26),(-11,-11)],'#46504e')
    else:
        poly([(2,-23),(-5,-21),(-22,-19),(-29,-15),(-12,-14),(-3,-16)],'#5b645c')
        poly([(-1,-21),(-6,-19),(-18,-17),(-10,-16),(-3,-18)],'#e3d5ae')


def walker(d,x,feet,s,phase):
    def p(a,b): return (x+a*s,feet+b*s)
    def line(pts,c,w): d.line([p(a,b) for a,b in pts],fill=c,width=max(1,round(w*s)),joint='curve')
    def poly(pts,c): d.polygon([p(a,b) for a,b in pts],fill=c)
    stride = math.sin(phase)*8
    for dx,step in [(-5,-stride),(4,stride)]:
        line([(dx,-30),(dx+step*.6,-15),(dx+step,-3)],'#2d3838',6)
        line([(dx+step-1,-2),(dx+step+7,-1)],'#222a2b',4)
    poly([(-11,-73),(-20,-50),(-24,-24),(-12,-20),(9,-22),(17,-26),(10,-61),(6,-73)],'#344746')
    poly([(-11,-70),(-15,-51),(-18,-30),(-12,-28),(-5,-66)],'#516363')
    poly([(-9,-79),(-10,-91),(-3,-99),(8,-96),(13,-87),(16,-83),(12,-81),(12,-76),(6,-72)],'#be9776')
    poly([(-14,-84),(-14,-92),(-10,-99),(0,-102),(9,-98),(10,-93),(14,-90),(3,-91),(-3,-81),(-8,-76)],'#373e41')
    poly([(-13,-78),(6,-79),(10,-73),(0,-70),(-10,-72),(-25,-63),(-34,-64),(-23,-70)],'#b86548')
    line([(8,-64),(14,-53),(28,-62)],'#475958',8)
    line([(27,-62),(30,-64)],'#c49d7b',5)


def reeds(d,x,y,s,seed,season,sway):
    rng = random.Random(seed)
    c = SEASONS[season][6]
    light = mix(rgb(c),rgb(SEASONS[season][5]),.4)
    for j in range(26):
        off = rng.uniform(-36,36)*s
        length = rng.uniform(16,76)*s
        bend = (rng.uniform(-35,26)+sway)*s
        start=(x+off,y+rng.uniform(0,16)*s)
        end=(x+off+bend,y-length)
        d.line(bez(start,(x+off+bend*.65,y-length*.35),end),fill=c,width=max(1,round(s)))
        if j%4 == 0:
            d.line((end[0],end[1],end[0]+4*s,end[1]-12*s),fill=c,width=max(2,round(s*2.6)))
        else:
            d.polygon([(x+off,y),(x+off+bend*.24,y-length*.59),end],fill=light if j%5==2 else c)


def particles(d,season,t,dry=None):
    rng = random.Random(902)
    count = {'spring':135,'summer':12,'autumn':30,'winter':110}[season]
    for i in range(count):
        ox,oy = rng.random()*W,rng.random()*H
        f = rng.random()
        if season == 'spring':
            x,y = (ox-t*(63+f*42))%(W+20)-10,(oy+t*(160+f*100))%(H+28)-14
            if dry and abs(x-dry[0])<dry[2]*.98 and y>=dry[1]: continue
            d.line((x,y,x-3-f*2,y+7+f*6),fill='#c7d0c6' if i%3 else '#84999a')
        elif season == 'winter':
            x = (ox-t*(9+f*13)+math.sin(t+f*8)*9)%(W+10)-5
            y = (oy+t*(13+f*24))%(H+10)-5
            if dry and abs(x-dry[0])<dry[2]*.94 and y>=dry[1]: continue
            r=1 if f<.74 else 2
            d.ellipse((x,y,x+r,y+r),fill='#e7e6dd')
        else:
            x = (ox+t*(10+f*35))%(W+15)-8
            y = (oy+t*(8+f*16)+math.sin(t*2+i)*7)%(H+15)-8
            d.polygon([(x,y),(x+3+f*4,y-2),(x+1,y+2+f*2)],fill='#d7a062' if season=='autumn' else '#ddd4a1')


@lru_cache(maxsize=1)
def overhead_leaves():
    # Two boughs outside the summer frame cast a soft, much larger moving near cel.
    layer=Image.new('L',(1000,320))
    d=ImageDraw.Draw(layer)
    rng=random.Random(228)
    for x0,width in [(180,130),(640,108)]:
        for i in range(9):
            ax=x0+rng.uniform(-width*.65,width*.65)
            ex=ax+rng.uniform(28,75)
            ey=rng.uniform(202,288)
            stem=bez((ax,0),(ax+51,86),(ex,ey),20)
            d.line(stem,fill=55,width=2)
            for j,(px,py) in enumerate(stem[4:]):
                sign=1 if j%2 else -1
                dx=sign*rng.uniform(5,16)
                dy=rng.uniform(12,29)
                d.polygon([(px,py),(px+dx,py+dy*.4),(px+dx*.85,py+dy),
                           (px+dx*.24,py+dy*.45)],fill=rng.randint(35,65))
    return layer.filter(ImageFilter.GaussianBlur(1.3))


def passing_bough(image,t,move):
    # The projected foliage crosses dyed paper while the sky stays luminous.
    # Reuse the actual roof ink to cut the shape: hue excludes bird, bank and pole.
    arr=np.asarray(image)
    red,green,blue=[arr[:,:,i].astype(np.int16) for i in range(3)]
    cloth=Image.fromarray(np.uint8((red>green+41)&(green>blue+11)&(red>132))*255)
    shift=int(-70+move*1.25+15*math.sin(t*1.7))
    sh=Image.new('L',image.size)
    sh.paste(overhead_leaves(),(-shift,0))
    sh=ImageChops.multiply(sh,cloth)
    image.paste('#393f36',(0,0,W,H),sh)


def frame(shot,t):
    s = shot['season']
    kind = shot['id']
    u = t/shot['seconds']
    move = shot['truck']*ease(u)
    horizon = {'bank':216,'shelter':266,'ride':235,'leave':287,'wait':224,'return':264}[kind]
    bg,mid,land=plates(s,horizon)
    def window(layer, factor):
        start=round(90+move*factor)
        return layer.crop((start,0,start+W,H))
    image=window(bg,.13)
    m=window(mid,.4)
    image.paste(m,mask=m.getchannel('A'))
    d=ImageDraw.Draw(image)
    if kind in ('bank','wait','ride'):
        willow(d,s,132-move*.68,382,1.08,72)
        willow(d,s,755-move*.68,365,.68,12)
    land=window(land,.86)
    image.paste(land,mask=land.getchannel('A'))
    dry=None
    if kind in ('bank','wait'):
        x=215+ease(u)*242 if kind=='bank' else 300+math.sin(t*1.3)*.8
        feet = 391+(abs(math.sin(t*5))*2.2 if kind=='bank' else 0)
        cx,tip,rad=x+27,feet-163,86
        d.line((cx,tip,cx,feet-58),fill='#6a4d39',width=3)
        walker(d,x,feet,1,t*5 if kind=='bank' else .13)
        edge=umbrella(d,cx,tip,rad)
        dry=(cx,edge,rad)
        if kind=='bank':
            bird(d,564-move*.5,386,.61,face=-1)
        else:
            for i in range(9):
                xx = cx-73+17*i
                yy = tip+rad*.43*(1-math.sqrt(max(0,1-((xx-cx)/rad)**2)))
                d.line((xx,yy,xx+4,yy-.5),fill='#d6d7c9',width=2)
    if kind=='shelter':
        cx = -25+ease(u/.49)*287
        tip,rad=135,255
        d.line((cx,tip,cx,454),fill='#76563d',width=8)
        dip=roof_dip(shot,t)
        edge=umbrella(d,cx,tip,rad,dip)
        dry=(cx,edge,rad)
        # A textured bank stone gives the feet an uninterrupted horizon contact.
        base_x=493
        ground=375
        d.polygon([(443,390),(457,378),(479,ground-1),(510,ground-1),
                   (531,381),(541,392),(518,397),(455,397)],fill='#6a7770')
        d.line([(457,378),(479,ground-1),(510,ground-1),(530,381)],fill='#adb1a0',width=2)
        d.line([(467,388),(483,384),(499,385)],fill='#86928a',width=2)
        # The outer arc clears the canopy hem, then the bird turns onto the roof.
        progress=flight_phase(shot,t)
        perch_x=cx+rad*.77
        perch_y=canopy_y(tip,rad,.77,dip)
        if progress <= .48:
            h=ease(progress/.48)
            bx=base_x+h*97
            by=ground+h*(perch_y-ground-46)
        else:
            h=ease((progress-.48)/.52)
            bx=base_x+97+h*(perch_x-base_x-97)
            by=perch_y-46*(1-h)
        face=1 if progress<.46 else -1
        if progress == 0:
            face=-1 if u<.45 else 1
        bird(d,bx,by,1.4-.25*progress,-math.cos(progress*math.pi*5),face,
             flying=0<progress<1)
    if kind in ('ride','leave','return'):
        cx,tip,rad = (111-move*.5,185+math.sin(t*2.7)*2,290) if kind=='ride' else (93-move*.35,238,287)
        if kind=='return': cx,tip,rad = 143-move*.35,239,252
        d.line((cx,tip,cx,450),fill='#775740',width=7)
        dip=roof_dip(shot,t) if kind=='return' else 0
        edge=umbrella(d,cx,tip,rad,dip)
        dry=(cx,edge,rad)
        perchx=cx+rad*.82
        perchy=canopy_y(tip,rad,.82,dip)
        if kind=='ride':
            bird(d,perchx,perchy,1.02)
        elif kind=='leave':
            phase=flight_phase(shot,t)
            flight=ease(phase)
            bird(d,perchx+flight*525,perchy-218*flight-17*math.sin(math.pi*flight),1.1-flight*.35,-math.cos(phase*math.pi*9),flying=flight>0)
        else:
            phase=flight_phase(shot,t)
            flight=1-ease(phase)
            bird(d,perchx+flight*525,perchy-flight*192-24*math.sin(math.pi*flight),1.22-flight*.55,-math.cos(phase*math.pi*10),face=-1,flying=phase<1)
    if kind=='ride':
        passing_bough(image, t, move)
    particles(d,s,t,dry)
    # Fast near cel partially wipes the banks and creates frame-edge silhouettes.
    for j,(x,scale) in enumerate([(-8,1.25),(98,.66),(682,.9),(798,1.28),(928,.85)]):
        reeds(d,x-move*1.35,450,scale,50+j,s,math.sin(t*1.7)*4)
    return ImageChops.add(image,paper(s),offset=-128)
