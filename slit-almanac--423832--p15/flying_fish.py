"""Original two-colour-inspired flying-fish drawings. No input assets or fonts."""
import csv
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

W,H = 780,500
SS = 2
INK="#102d40"
NIGHT="#15394d"
DEEP="#172d40"
CREAM="#ffe3ae"
LIGHT="#efe4c0"
CORAL="#fb7954"
SEA="#237b85"
JADE="#6aada3"


class Print:
    def __init__(self):
        self.image=Image.new("RGB",(W*SS,H*SS),INK)
        self.d=ImageDraw.Draw(self.image)

    def coords(self,points):
        return [(round(x*SS),round(y*SS)) for x,y in points]

    def poly(self,points,color):
        self.d.polygon(self.coords(points),fill=color)

    def line(self,points,color,width=1):
        self.d.line(self.coords(points),fill=color,width=max(1,round(width*SS)),joint="curve")

    def circle(self,x,y,r,color):
        self.d.ellipse(((x-r)*SS,(y-r)*SS,(x+r)*SS,(y+r)*SS),fill=color)


def background(p):
    rng=random.Random(641)
    p.poly([(0,0),(W,0),(W,H),(0,H)],NIGHT)
    # Horizontal engraved notches open up the unprinted night around the moon.
    for i in range(1400):
        x,y=rng.uniform(0,W),rng.uniform(0,H)
        p.line([(x,y),(x+rng.uniform(.45,3),y-.1)],rng.choice(["#1c4354","#133549"]),.55)
    cx,cy,rad=572,164,108
    p.circle(cx,cy,rad,"#f38b62")
    for i in range(520):
        x,y=rng.uniform(-rad,rad),rng.uniform(-rad,rad)
        if x*x+y*y<(rad-3)**2:
            length=min(max(1,rad*(.8+y/rad)*.08),math.sqrt(rad**2-y*y)-x)
            p.line([(cx+x,cy+y),(cx+x+max(.5,length),cy+y)],rng.choice(["#ffac78","#e67a59"]),.65)
    # Cut strips out of the lower disc to suggest haze.
    for i in range(9):
        yy=cy+54+i*6
        p.line([(cx-rad,yy),(cx+rad,yy+1)],NIGHT,1+i*.22)
    for i in range(45):
        x,y=rng.uniform(0,W),rng.uniform(4,H*.65)
        if (x-cx)**2+(y-cy)**2>(rad+5)**2:
            p.circle(x,y,rng.choice([.5,.7,1]),"#adc2af")
    for group in range(4):
        x,y=rng.uniform(10,350),rng.uniform(12,170)
        p.line([(x-2,y),(x+2,y)],CREAM,.7)
        p.line([(x,y-2),(x,y+2)],CREAM,.7)


def sea(p,t):
    rng=random.Random(9137)
    def wave(x,row):
        drift=t*(10+row*.23)
        return (292+row*8.8 + .13*(W-x)
                + 13*math.sin(x/45+row*.15+drift*.016)
                + 11*math.sin(x/89-row*.19+1.7) + 5*math.cos(x/21+row*.025))
    top=[(x,wave(x,0)) for x in range(-4,W+5,4)]
    p.poly(top+[(W+4,H),(-4,H)],"#144a5b")
    for row in range(31):
        pts=[(x,wave(x,row)) for x in range(-4,W+5,3)]
        c=("#307b80","#538c89","#235b6a","#0c4254","#296c76")[row%5]
        p.line(pts,c,1.3 if row<7 else .9)
        for i in range(20):
            xx=rng.uniform(-5,W)
            if math.sin(xx/41+row*.21)>rng.uniform(-.7,.9):
                length=rng.uniform(6,36)
                pts=[(x,wave(x,row)-1.5) for x in np.linspace(xx,xx+length,10)]
                p.line(pts,rng.choice(["#67a39b","#95b8a4",SEA]),.8)
    # Flat whitecaps: small broken hand-cut arcs crossing several contour bands.
    for i in range(90):
        x=rng.uniform(0,W)
        row=rng.uniform(0,20)
        y=wave(x,row)
        p.line([(x,y),(x+3,y-1),(x+8,y-.5)],rng.choice([JADE,"#a4b7a0"]),.8)


def fish(p,cx,cy,length,angle,beat,style=0):
    ca,sa=math.cos(angle),math.sin(angle)
    scale=length/200
    def xy(x,y):
        return cx+(x*ca-y*sa)*scale,cy+(x*sa+y*ca)*scale
    def poly(points,color):
        p.poly([xy(x,y) for x,y in points],color)
    def line(points,color,width=1):
        p.line([xy(x,y) for x,y in points],color,max(.45,width*scale))
    def circle(x,y,r,color):
        u,v=xy(x,y)
        p.circle(u,v,r*scale,color)
    def ribbon(root, rim, rib, base, accent):
        poly([root]+rim+[root],INK)
        a=np.array(root,dtype=float)
        edge=[np.array(v,dtype=float) for v in rim]
        for i,(b,c) in enumerate(zip(edge,edge[1:])):
            poly([a+(b-a)*.05,a+(b-a)*.96,a+(c-a)*.96],
                 base if i%4!=1 else accent)
            # Fan rays close into a thin, pointed end.
            poly([a+(b-a)*.14,b*.96+a*.04,a+(b-a)*.40+np.array([2,0])],rib)
            for fraction in (.55,.68,.8):
                line([a+(b-a)*fraction,a+(c-a)*(fraction+.012)],rib,.48)
        line(rim,INK,.8)
    flap=math.sin(beat)
    # Far pectoral fin above the spine. Curved, scalloped trailing edge.
    rim=[(-91,-86-9*flap),(-77,-83-7*flap),(-67,-82-6*flap),(-51,-75-6*flap),
         (-37,-71-5*flap),(-20,-60-5*flap),(-7,-50-4*flap),(7,-36-3*flap),(17,-18)]
    ribbon((34,-5),rim,"#2a5f68","#79aaa0","#c9c8a4")
    # Forked caudal fin, with a longer ventral lobe.
    tail=[(-65,-3),(-101,-32),(-94,-9),(-87,0),(-101,26),(-111,40),(-83,23),(-64,8)]
    poly(tail,INK)
    poly([(-68,-2),(-98,-28),(-85,1),(-105,34),(-82,20),(-67,8)],CORAL)
    for dest in [(-96,-24),(-90,-12),(-84,1),(-92,21),(-100,30)]:
        line([(-70,3),dest],"#8c4b45",1)
    # Body sampled as two convex curves around the spine.
    xs=np.linspace(-76,97,94)
    def profile(x):
        u=max(0,min(1,(x+76)/173))
        return math.sin(math.pi*u)**.70*(.5+.8*u)
    def top(x): return -23*profile(x)+1.1*math.sin(x/31)
    def bot(x): return 19*profile(x)+2.0*math.sin(x/38)
    def band(a,b,color):
        upper=[(x,top(x)+(bot(x)-top(x))*a) for x in xs]
        lower=[(x,top(x)+(bot(x)-top(x))*b) for x in xs[::-1]]
        poly(upper+lower,color)
    band(0,1,INK)
    band(.05,.93,"#d5d4ad")
    band(.06,.43,"#518d8a" if style%2==0 else "#a3a892")
    band(.35,.45,INK)
    band(.45,.53,"#ff9a67")
    band(.61,.67,"#f3dda5")
    # Impression marks follow the body, thinning toward the caudal peduncle.
    for row in range(4):
        for x in range(-60+row%2*3,53,6):
            y=top(x)+(bot(x)-top(x))*(.1+row*.063)
            line([(x-1,y),(x+.5,y+1.4),(x+2.5,y+.7)],INK,.65)
    line([(x,top(x)) for x in xs],INK,1.2)
    line([(x,bot(x)) for x in xs],INK,1.2)
    line([(68,-12),(64,-9),(62,-3),(64,4),(68,8)],INK,1.6)
    line([(64,-13),(60,-9),(58,-5)],CREAM,.8)
    circle(77,-5,4.6,INK)
    circle(76.4,-5.4,2.7,CREAM)
    circle(77.5,-5.4,1.55,INK)
    line([(88,-1),(93,-1),(96,0)],INK,1)
    # Foreground wing is a separate impression with vermilion registration.
    rim=[(-83,42+13*flap),(-76,46+11*flap),(-67,46+10*flap),(-57,45+8*flap),
         (-49,44+7*flap),(-36,41+6*flap),(-23,37+5*flap),(-8,30+4*flap),
         (6,22+3*flap),(20,15),(31,8)]
    ribbon((43,0),rim,"#394f51",CREAM,"#e8aa77")
    line([(43,0),(36,4),(26,7),(13,9)],INK,1.7)


def draw(p,t):
    sea(p,t)
    # Far beyond the large fish, a pair of smaller fish break the surface.
    fish(p,35+325*t,265-75*math.sin(math.pi*t),95,-.25+.25*t,7*t+4,1)
    fish(p,148+280*t,307-82*math.sin(math.pi*t+.25),132,-.36+.4*t,8*t+1)
    # Largest fish rises towards the moon then levels out.
    fish(p,130+465*t,281-108*math.sin(math.pi*t*.95)-50*t,320,
         -.37+.44*t,7.5*t+.6)
    fish(p,500+283*t,322-68*math.sin(math.pi*t+.25),105,-.3+.35*t,9*t+2,1)


def sequence(folder, count=57):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    base=Print()
    background(base)
    # Each image owns its timestamp. Quadratic spacing simulates a variable-rate camera.
    with (folder/"frames.csv").open("w",newline="") as out:
        writer=csv.writer(out)
        writer.writerow(["seconds","path"])
        for i in range(count):
            phase=i/(count-1)
            t=.78*phase+.22*phase**2
            p=Print.__new__(Print)
            p.image=base.image.copy()
            p.d=ImageDraw.Draw(p.image)
            draw(p,t)
            name=f"f{i:03}.png"
            p.image.resize((W,H),Image.Resampling.LANCZOS).save(folder/name)
            writer.writerow([f"{8*t:.9f}",name])


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("new_directory",type=Path)
    sequence(ap.parse_args().new_directory)
