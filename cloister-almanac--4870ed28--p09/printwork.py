"""Vector press for the ferry keeper's book. All coordinates below are in points."""
from math import cos, pi, sin
import random
import fitz
from cipher import encode

PAPER, INK, RUST, TIDE, FADE, WASH, WHITE = (
    "#f7f1e2", "#193830", "#a84229", "#466d60", "#77796a", "#d6d2ab", "#fffcf3")


def rgb(value):
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def box(p, x, y, w, h, c):
    p.draw_rect((x, y, x+w, y+h), color=None, fill=rgb(c))


def dot(p,x,y,r,c):
    p.draw_circle((x,y),r,color=None,fill=rgb(c))


def poly(p, points, c):
    p.draw_polyline(points, color=None, fill=rgb(c), closePath=True)


def lines(p, paths, color=INK, width=1):
    sh = p.new_shape()
    for path in paths:
        if len(path) > 1:
            sh.draw_polyline(path)
    sh.finish(color=rgb(color), width=width, closePath=False)
    sh.commit()


def txt(p,x,y,s,size=10,font='helv',color=INK):
    p.insert_text((x,y),s,fontsize=size,fontname=font,color=rgb(color))


def glyph(p,x,y,n,scale=3, color=INK):
    seg = encode(n) if n else [(0,-3,0,3)]
    lines(p,[[(x+a*scale,y+b*scale),(x+c*scale,y+d*scale)] for a,b,c,d in seg],
          color, max(.6,.43*scale))


def diamond(p,x,y,r=3,c=RUST):
    poly(p,[(x,y-r),(x+r,y),(x,y+r),(x-r,y)],c)


def engraving(p, frame, month, level):
    """Draw a new tide plate in a 500 by 180 virtual window, with a fixed datum."""
    x,y,w,h=frame
    def pt(u,v):
        return x+w*u/500, y+h*v/180
    def area(points,c):
        poly(p,[pt(a,b) for a,b in points],c)
    def cuts(paths,col,weight):
        lines(p,[[pt(a,b) for a,b in path] for path in paths],col,weight*w/500)
    rng=random.Random(9723+month)
    box(p,x,y,w,h,WASH)
    sunx=84+month*22
    suny=55-15*sin(month*pi/12)
    radius=min(31,39*h*500/(180*w))
    sun = [(sunx+radius*cos(i*pi/48),suny+radius*w*180/(500*h)*sin(i*pi/48)) for i in range(96)]
    area(sun,RUST)
    def ridge(t):
        return 54 + 14*sin(.016*t+.7) + 12*cos(.027*t-1) + 4*sin(.073*t)
    # The light sky carries only interrupted, parallel burr marks.
    sky=[]
    for v in range(7,62,4):
        for t in range(0,500,11):
            if abs(t-sunx)>38 and v<ridge(t)-6 and rng.random()<.18:
                sky.append([(t,v),(min(t+3+rng.random()*10,500),v-.6)])
    cuts(sky,TIDE,.45)
    xs=list(range(0,501,4))
    area([(t,ridge(t)) for t in xs]+[(500,180),(0,180)],TIDE)
    def near(t):
        return 87+12*sin(t*.02-1.3)+5*cos(.06*t)+5*sin(.04*t)
    flutes=[]
    for t in range(1,496,4):
        top=ridge(t)+2
        bot=min(near(t)-2,top+5+12*(.5+.5*cos(.037*t)))
        if top<bot:
            flutes.append([(t,top),(t+2.3,(top+bot)/2),(t+4,bot)])
    cuts(flutes,WASH,.62)
    area([(t,near(t)) for t in xs]+[(500,180),(0,180)],INK)
    bank=[]
    for t in range(1,494,3):
        v=near(t)+2+rng.random()*3
        bank.append([(t,v),(t+3,v+3.5),(t+5,v+7+rng.random()*4)])
    cuts(bank,TIDE,.9)
    # Jetty, station, descending steps. The water block masks the submerged part.
    area([(0,106),(72,106),(72,113),(95,113),(95,120),(118,120),
          (118,127),(141,127),(141,134),(164,134),(164,141),(187,141),
          (187,148),(210,148),(210,155),(0,155)],PAPER)
    if month<10:
        area([(19,103),(19,74),(52,59),(77,74),(77,103)],PAPER)
        area([(14,75),(50,55),(82,73),(79,77),(50,61),(17,80)],INK)
        area([(26,103),(26,83),(39,79),(39,103)],INK)
        area([(50,82),(68,82),(68,94),(50,94)],TIDE)
        cuts([[(59,81),(59,95)],[(49,88),(69,88)]],PAPER,1)
    water=150-4.9*level
    def surface(t):
        return water+1.4*sin(t*.022+month)+.5*sin(t*.081)
    area([(t,surface(t)) for t in xs]+[(500,180),(0,180)],TIDE)
    waterlines=[]
    for v in range(int(water)+3,179,3):
        t=rng.uniform(-14,3)
        while t<500:
            length=rng.uniform(8,53)
            a=max(0,t)
            b=min(500,t+length)
            if b>a:
                waterlines.append([(a+(b-a)*k/5, v+sin((a+(b-a)*k/5)*.09+v*.5)*.74)
                                   for k in range(6)])
            t+=length+rng.uniform(3,16)
    cuts(waterlines,WASH,.55)
    # Ferry at anchor; concentric water cuts act as its reflection.
    bx=102+(month*13)%120
    by=surface(bx)+4
    area([(bx-29,by-4),(bx-12,by-1),(bx+20,by-2),(bx+32,by-8),(bx+22,by+2),
          (bx-12,by+4),(bx-24,by+1)],INK)
    cuts([[(bx-5,by),(bx+9,by-19)],[(bx+3,by-9),(bx+10,by-14)]],INK,1.1)
    # Measuring stave: asymmetric black face, paper notches, red datum and grain.
    if month >= 11:
        # The final two plates move the reader inside the keeper's house.
        # The old landing is visible only through the opening.
        area([(0,0),(62,0),(62,180),(0,180)],INK)
        area([(62,0),(322,0),(322,23),(62,23)],INK)
        area([(62,156),(322,156),(322,180),(62,180)],INK)
        area([(322,0),(500,0),(500,180),(322,180)],INK)
        timber=[]
        for t in range(2,500,5):
            for ya,yb in ([(2,177)] if t<59 or t>324 else [(2,21),(158,177)]):
                timber.append([(t+1.2*sin(v*.055+t),v) for v in range(ya,yb,3)])
        cuts(timber,TIDE,.75)
        cuts([[(64,24),(319,24),(319,153),(64,153),(64,24)]],WASH,1.1)
        if month==11:
            # The staff stored on two brackets beneath the eaves.
            area([(12,49),(479,32),(479,45),(12,63)],PAPER)
            cuts([[(a,49-(a-12)*.036),(a,56-(a-12)*.036)] for a in range(23,478,9)],INK,1.4)
            cuts([[(103,58),(103,68),(113,68)],[(397,48),(397,58),(407,58)]],RUST,3)
            return
        # The child marks a new height at home beside the old flood line.
        cuts([[(382,87),(443,87)],[(388,77),(409,77)],[(390,92),(403,92)]],WASH,1.2)
    gx=354
    area([(gx,15),(gx+21,12),(gx+24,177),(gx+3,180)],INK)
    area([(gx,15),(gx+13,13),(gx+15,178),(gx+3,180)],PAPER)
    for i in range(22):
        yy=150-4.9*i
        cuts([[(gx+3,yy),(gx+(13 if i%2==0 else 8),yy-1)]],INK,1.15)
    cuts([[(gx+17,25),(gx+18,50),(gx+16,65)],[(gx+18,84),(gx+20,115)],
          [(gx+20,124),(gx+21,159)]],TIDE,.8)
    yy=150-4.9*level
    area([(gx-4,yy-2),(gx+23,yy-5),(gx+23,yy),(gx-4,yy+3)],RUST)
    if month==12:
        cuts([[(gx+17,90),(gx+28,87),(gx+35,88)]],RUST,2)
    if 8<=month<=10:
        cuts([[(gx+19,90),(gx+38,85),(gx+48,73)],
              [(gx+38,85),(gx+45,81),(gx+49,76)]],PAPER,1.2)
    # Two birds cut into the empty sky at a fixed distance from the post.
    for i in range(2 if month<11 else 0):
        a=421+i*21
        b=22+i*9+4*sin(month)
        area([(a-9,b-4),(a-3,b-3),(a,b),(a+7,b-3),(a+10,b-3),
              (a+1,b+2),(a,b+5),(a-1,b+1)],INK)
