"""Original miniature screenprints. Coordinates are in a 520 by 390 plate."""
from pathlib import Path
from math import sin, cos, pi
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
P = Path(__file__).parent
W, H = 520,390
def plate(name,bg):
    global im,d,r
    im=Image.new('RGB',(W,H),bg)
    d=ImageDraw.Draw(im)
    r=random.Random(name)
def finish(name):
    a=np.array(im,dtype=float)
    g=np.random.default_rng(100+sum(name.encode()))
    coarse=Image.fromarray(np.uint8(g.uniform(0,255,(44,63)))).resize((W,H),Image.Resampling.BICUBIC)
    n=(np.asarray(coarse,dtype=float)-128)*.075+g.normal(0,5.8,(H,W))
    a+=n[:,:,None]
    # Worn flecks where screen ink failed to bite into the sheet.
    dots=g.uniform(0,1,(H,W))<.012
    a[dots]=a[dots]*.77+np.array([226,210,169])*.23
    Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/(name+'.webp'),quality=88)
def poly(points,c):d.polygon(points,c)
def oval(box,c):d.ellipse(box,c)
def line(points,c,w=2):d.line(points,c,width=w,joint='curve')
def mountain(name,sky,sun,back,mid,front,water):
    plate(name,sky)
    oval((269,20,403,154),sun)
    for y in range(27,147,5):
        xspan=(67**2-(y-87)**2)**.5
        line([(336-xspan,y),(336+xspan,y)],sky,1)
    ranges=[([(0,212),(92,148),(133,161),(214,106),(287,152),(360,117),(417,143),(520,87)],back), ([(0,158),(46,140),(95,183),(170,144),(211,160),(280,188),(350,151),(440,179),(520,147)],mid), ([(0,233),(74,196),(112,205),(178,188),(226,218),(298,198),(376,229),(446,201),(520,204)],front)]
    for coords,color in ranges:
        jag=[]
        for (x,y),(x1,y1) in zip(coords,coords[1:]):
            for vx in range(x,x1,3):
                f=(vx-x)/(x1-x)
                jag.append((vx,y+(y1-y)*f+r.uniform(-2,2)))
        jag.append(coords[-1]);poly(jag+[(520,390),(0,390)],color)
    poly([(0,268),(88,249),(151,252),(222,240),(294,245),(378,226),(451,219),(520,221),(520,390),(0,390)],water)
    for i in range(290):
        y=r.randrange(258,392);x=r.randrange(520);length=r.uniform(2,52)
        line([(x,y),(x+length,y+r.random()*1.4)],r.choice([mid,back,water]),1)
    # Near-bank silhouette.
    poly([(0,236),(65,244),(116,263),(87,273),(164,287),(83,295),(33,289),(0,300)],front)
    finish(name)
def leaves(name,paper,ink,ochre):
    plate(name,paper)
    oval((275,55,445,225),ochre)
    for x in range(0,520,5): 
        if r.random()<.23:line([(x,0),(x-11,390)],paper,1)
    # Paired willow leaves. Each rib follows its own branching stem.
    for sx,sy,dx,dy,bow in [(82,437,166,-420,-54),(125,408,302,-273,-35),(-19,358,97,-285,36),(272,411,200,-200,-25)]:
        pts=[(sx+dx*t+bow*sin(t*pi),sy+dy*t) for t in np.linspace(0,1,40)]
        line(pts,ink,5)
        for j in range(2,12):
            t=j/13;bx=sx+dx*t+bow*sin(t*pi);by=sy+dy*t
            for k in (-1,1):
                a=(-1.05 if k==1 else -2.65)+r.uniform(-.17,.17)
                L=75*(1-.48*t)*r.uniform(.75,1.2); ww=L*.143
                shape=[]
                for side in (1,-1):
                    for f in (np.linspace(0,1,18) if side==1 else np.linspace(1,0,18)):
                        shape.append((bx+cos(a)*L*f-sin(a)*ww*sin(pi*f)*side,by+sin(a)*L*f+cos(a)*ww*sin(pi*f)*side))
                poly(shape,ink);line([(bx,by),(bx+.85*cos(a)*L,by+.85*sin(a)*L)],paper,1)
    finish(name)
def vessel(name,bg,table,ink,lite,form):
    plate(name,bg)
    poly([(0,292),(520,259),(520,390),(0,390)],table)
    oval((105,320,438,348),ink)
    profiles=[[(0,80),(45,80),(40,92),(28,96),(29,135),(68,161),(84,190),(82,221),(64,278),(37,312),(39,325),(0,327)],
              [(0,61),(50,61),(45,77),(34,84),(37,121),(57,159),(65,219),(54,283),(38,320),(0,325)],
              [(0,130),(56,130),(53,145),(48,147),(81,179),(94,220),(92,272),(67,312),(48,325),(0,325)]]
    pts=profiles[form];cx=256
    if form!=1:
        for sign in [-1,1]:
            xx=cx+sign*64; oval((xx-47,141,xx+47,235),ink);oval((xx-31,150,xx+31,220),bg)
    poly([(cx+x,y) for x,y in pts]+[(cx-x,y) for x,y in pts[::-1]],ink)
    for y in (169,173,180,249,254,258):line([(cx-50,y),(cx+50,y+1)],lite,2)
    for i in range(-2,3):
        xx=cx+20*i
        for j in range(3):
            line([(xx-10,192+15*j),(xx,184+15*j),(xx+10,192+15*j)],lite,3)
    for i in range(210):
        xx=r.gauss(cx-15,18);yy=r.uniform(86,311)
        if abs(xx-cx)<24: line([(xx,yy),(xx+1,yy+r.uniform(1,6))],lite,1)
    finish(name)
def flowers(name,paper,petal,dark,ochre):
    plate(name,paper)
    for x,y,rad in [(173,142,63),(337,95,58),(386,233,48),(95,267,36),(258,197,38)]:
        pts=[(x,y),(x+8,y+58),(240+(x-240)*.62,306),(235+(x-235)*.49,394)]
        line(pts,dark,5)
        for j in range(11):
            a=2*pi*j/11+r.uniform(-.12,.12);cx=x+cos(a)*rad*.48;cy=y+sin(a)*rad*.49
            oval((cx-rad*.29,cy-rad*.34,cx+rad*.29,cy+rad*.34),petal)
        oval((x-rad*.21,y-rad*.21,x+rad*.21,y+rad*.21),ochre)
        for i in range(17):
            xx=x+r.uniform(-8,8);yy=y+r.uniform(-8,8);oval((xx,yy,xx+2,yy+2),dark)
    finish(name)
def arches(name,paper,brick,shade,light):
    plate(name,paper)
    poly([(0,155),(520,46),(520,390),(0,390)],brick)
    for i in range(4):
        x=-32+155*i;y=131-i*25
        oval((x,y,x+104,y+137),shade);poly([(x,y+69),(x+104,y+69),(x+104,390),(x,390)],shade)
        poly([(x+84,y+38),(x+104,y+66),(x+104,390),(x+84,390)],light)
        for j in range(16):
            xx=x+52+cos(j*pi/15)*68;yy=y+69-sin(j*pi/15)*85
            line([(xx,yy),(xx+cos(j*pi/15)*10,yy-sin(j*pi/15)*10)],shade,1)
    poly([(0,310),(520,233),(520,390),(0,390)],light)
    for i in range(5):
        poly([(i*132-37,314-i*20),(i*132+14,306-i*20),(i*132+138,390),(i*132+55,390)],shade)
    finish(name)
def orbit(name,paper,a,b,c):
    plate(name,paper)
    d.rectangle((50,35,469,352),fill=c)
    for i in range(17):
        t=i/16;rad=143-i*6
        cx=231+36*t;cy=202-40*t
        oval((cx-rad,cy-rad,cx+rad,cy+rad),a if i%2==0 else c)
    poly([(50,285),(469,104),(469,142),(50,323)],b)
    finish(name)
mountain('evening-estuary','#e7b26f','#ab3b30','#bd7957','#845358','#483f52','#d4a685')
mountain('night-tide','#c9ceba','#ecb692','#8ba2a2','#497a7f','#224454','#96b9b1')
leaves('indigo-herbarium','#e3dec6','#254b65','#cc8950')
leaves('olive-branch','#d7c892','#2e554b','#e7ac60')
vessel('black-figure','#c5714d','#dba76d','#302d31','#d09a5e',0)
vessel('blue-flask','#c5c7ac','#9ea49b','#215269','#c0a46c',1)
vessel('earth-bowl','#e5c499','#b98864','#713e38','#eac395',2)
flowers('marigold-study','#d6ba88','#af4d32','#3a5044','#e7c46a')
flowers('night-garden','#333f5a','#cebfc2','#979e86','#c37750')
arches('south-arcade','#d7bd87','#ba7958','#694454','#edbf85')
arches('pool-arcade','#c4ccbd','#70928d','#394f64','#d6c49d')
orbit('folded-orbit','#d3ccba','#9d5239','#e8b555','#434951')
