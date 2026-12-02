"""Render an original engraved panorama of the fictional Bracken Estuary."""
from PIL import Image, ImageDraw, ImageChops
import math, random
from pathlib import Path
random.seed(491)
W,H=1300,660
im=Image.new('RGB',(W,H),'#e8ddbb')
d=ImageDraw.Draw(im)
def poly(p,c): d.polygon(p,fill=c)
def line(p,c,w=1): d.line(p,fill=c,width=w,joint='curve')
def pnt(x,y): return round(x),round(y)
# Pale wash, broad setting sun, streaks of air.
for y in range(185):
    f=y/185
    d.line((0,y,W,y),fill=tuple(round(a+(b-a)*f) for a,b in zip((221,222,198),(248,223,178))))
d.ellipse((874,9,1017,152),fill='#e9a768')
for _ in range(125):
    x=random.randrange(W);y=random.randrange(125);line([(x,y),(x+random.randrange(8,74),y)],'#dbd5b8')
def ridge(base,amp,tones,rough=1):
    coords=[]
    for x in range(-10,W+12,4):
        h=base+amp*(.45*math.sin(x/107)+.27*math.sin(x/49+2)+.23*math.cos(x/22)+.1*math.cos(x/7))+random.random()*rough
        coords.append((x,int(h)))
    poly(coords+[(W,H),(0,H)],tones[0])
    for i in range(len(coords)-3):
        x,y=coords[i]
        if random.random()<.64:
            lo=random.randint(10,45);dx=random.randint(3,17)
            line([(x,y+2),(x-dx/3,y+lo*.5),(x-dx,y+lo)],tones[1])
ridge(108,35,('#b0b7a0','#a3ae96'),2)
ridge(141,42,('#839b89','#728f7e'),2)
ridge(173,26,('#648571','#597b67'),2)
# The tidal reach and variegated reflections.
poly([(0,185),(W,173),(W,H),(0,H)],'#80a59a')
for _ in range(2400):
    y=random.randrange(177,H); x=random.randrange(W); stretch=int((y/H)*44+4)
    line([(x,y),(x+random.randint(3,stretch),y)],random.choice(['#a6bba3','#71978d','#c5ccad','#87ac9d']))
# Low brown islands of reeds.
def spit(cx,cy,wx,hy):
    pts=[(cx-wx,cy),(cx-wx*.6,cy-hy*.4),(cx-wx*.32,cy-hy),(cx,cy-hy*.6),(cx+wx*.45,cy-hy*.4),(cx+wx,cy)]
    poly(pts,'#75856a');line([pts[0],pts[-1]],'#eee2b9',2)
for _ in range(30):
    cy=random.randint(183,227);spit(random.randrange(W),cy,random.randrange(16,105),random.randrange(2,8))
# Farm terraces on the far bank and between creeks.
far=[(282,238),(488,210),(712,202),(958,197),(1300,189),(1300,384),(924,352),(745,295),(612,271)]
poly(far,'#b7b17d')
def quad(A,B,C,D,fill,stroke):
    poly([A,B,C,D],fill);line([A,B,C,D,A],stroke,2)
def lerp(a,b,t):return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
for row in range(5):
    for col in range(12):
        x=445+76*col+row*24;y=223+row*18-col*2.6
        A=(x,y);B=(x+70,y-2);C=(x+97,y+12);D=(x+24,y+16)
        quad(A,B,C,D,random.choice(['#a0a773','#a9ad72','#c8b982','#8e9f75']),'#b9b68b')
        for j in range(8):
            p=lerp(A,B,(j+.4)/8);q=lerp(D,C,(j+.4)/8);line([p,q],'#778c66')
# Sloping reed bank cuts into the central channel.
near=[(-52,267),(85,252),(217,247),(313,250),(414,259),(544,276),(590,287),(484,298),(378,305),(288,318),(174,332),(163,346),(215,359),(368,374),(486,387),(586,383),(692,368),(787,355),(883,357),(937,369),(1001,404),(1090,417),(1300,425),(1300,H),(0,H)]
poly(near,'#b5ae79')
line(near[:-3],'#516e5e',4)
# Right shore: fields continue along the wide bend.
right=[(812,292),(958,288),(1081,282),(1300,279),(1300,498),(1167,463),(1100,421),(1040,387),(956,367),(889,337)]
poly(right,'#bfb887');line(right[:4],'#627c67',3)
# Fishing village. Roof gables, chimneys, shadow walls.
def house(x,y,s):
    a=[(0,0),(11,-5),(23,0),(23,10),(10,15),(0,10)]
    tr=lambda points:[(x+i*s,y+j*s) for i,j in points]
    poly(tr(a),'#dfc99c');poly(tr([(10,5),(23,0),(23,10),(10,15)]),'#aa9d78')
    poly(tr([(-2,0),(7,-10),(17,-5),(10,5)]),'#a16e4f')
    poly(tr([(7,-10),(20,-13),(28,-4),(17,0)]),'#765e4a')
    line(tr([(-2,0),(7,-10),(20,-13),(28,-4)]),'#655f49',1)
    poly(tr([(3,6),(6,5),(6,10),(3,11)]),'#657468')
for i in range(31):
    x=540+random.randrange(273);y=202+(x-550)*-.029+random.randrange(16);house(x,y,random.uniform(.38,.7))
# Tower in the salt village.
x,y=688,195
poly([(x,y+13),(x+7,y+16),(x+15,y+10),(x+15,y-18),(x,y-18)],'#dfc594')
poly([(x+7,y+16),(x+15,y+10),(x+15,y-18),(x+7,y-15)],'#a99b75')
poly([(x-3,y-16),(x+7,y-36),(x+18,y-18),(x+7,y-13)],'#88674b')
def tree(x,y,s):
    line([(x,y),(x,y-11*s)],'#526c52',max(1,int(s)))
    poly([(x-4*s,y-4*s),(x-2*s,y-14*s),(x,y-26*s),(x+2*s,y-21*s),(x+4*s,y-6*s)],'#526e55')
    line([(x,y-23*s),(x-2*s,y-7*s)],'#70866a')
for _ in range(155):
    x=random.uniform(237,1250);y=204+random.uniform(-3,8)-max(x-500,0)*.018;tree(x,y,random.uniform(.18,.48))
# Salt ponds. Parallel masonry bunds and patterned water inside each quadrilateral.
for row in range(5):
    for col in range(7):
        x=-450+col*154+row*72;y=394+row*61-col*15
        if x>570 and row<2:continue
        if x>700:continue
        A=(x,y);B=(x+140,y-13);C=(x+199,y+38);D=(x+61,y+56)
        quad(A,B,C,D,random.choice(['#aab7a6','#c6c5ad','#d9d1b4','#94b1a4','#d6c3a5']),'#8e9076')
        for _ in range(75):
            p=lerp(lerp(A,B,random.random()),lerp(D,C,random.random()),random.random());line([p,(p[0]+random.uniform(2,15),p[1]-.8)],random.choice(['#d5d1b4','#ece0c1','#9fae9b']))
        line([D,C],'#eee1bd',4);line([B,C],'#7e8972',2)
# Large angular mineral heaps with streaked sunlit faces.
def mound(x,y,s):
    poly([(x-23*s,y),(x-4*s,y-18*s),(x+3*s,y-21*s),(x+26*s,y)],'#f1dfbd')
    poly([(x+3*s,y-21*s),(x+26*s,y),(x+5*s,y+2*s)],'#bdb5a0')
    line([(x-23*s,y),(x+5*s,y+2*s),(x+26*s,y)],'#928e79',1)
    for _ in range(int(20*s)):
        a=random.random();xx=x+3*s+(23*s)*a;yy=y-21*s+(21*s)*a
        line([(xx,yy+1),(xx+3*s,yy+4*s)],'#c9bfaa')
for x,y,s in [(268,433,1),(237,439,.7),(334,427,.65),(90,568,1.45),(149,576,1.18),(198,583,.75),(513,492,1),(466,498,.75)]:mound(x,y,s)
# East fields closer to the viewer.
for row in range(5):
    for col in range(5):
        x=776+col*169+row*18;y=394+row*72+col*12
        A=(x,y);B=(x+145,y+12);C=(x+177,y+67);D=(x+29,y+53)
        quad(A,B,C,D,random.choice(['#91a074','#a9ae75','#9caa77','#b7b47f']),'#aea77b')
        for j in range(17):
            p=lerp(A,B,(j+.5)/17);q=lerp(D,C,(j+.5)/17)
            line([p,q],'#6d8665',2);line([(p[0]+3,p[1]),(q[0]+3,q[1])],'#bfba82',2)
# A raised levee joins the fields to the distant salt village.
road=[(-12,330),(118,313),(237,295),(360,286),(484,281),(554,276)]
line(road,'#4e6d5e',9);line([(x,y-4) for x,y in road],'#cfbb84',5)
for i in range(50):
    x=random.randrange(507); y=324-46*(x/507)**.7
    line([(x,y),(x,y-random.randrange(2,6))],'#626f53')
for x,y,s in [(814,361,1.6),(838,367,1.3),(850,364,1),(1045,396,1.7),(1080,393,1),(1099,401,1.45),(972,345,.85)]:
    tree(x,y,s)
for x,y,s in [(926,342,1.1),(963,349,.88),(905,354,.8),(997,350,.72)]:house(x,y,s)
# Small skiffs and seabirds establish the scale.
for x,y,k in [(654,287,1),(710,321,1.15),(458,321,.65)]:
    poly([(x-9*k,y),(x+11*k,y-1),(x+6*k,y+3),(x-5*k,y+3)],'#596d5b')
    line([(x,y-1),(x,y-14*k)],'#6a735e');poly([(x-1,y-12*k),(x-7*k,y-2),(x-1,y-2)],'#f1dfb8')
for x,y,k in [(412,68,1),(429,63,.6),(352,85,.7),(1078,78,.7),(1094,71,.5)]:
    line([(x-8*k,y-3*k),(x-3*k,y-2*k),(x,y+1*k),(x+3*k,y-3*k),(x+7*k,y-4*k)],'#697c6e',2)
# A delicate paper grain and scattered ink flecks unite the print.
pix=im.load()
for y in range(H):
    for x in range(W):
        v=random.choice((-5,-3,-2,-1,0,1,2,3,5));r,g,b=pix[x,y];pix[x,y]=(r+v,g+v,b+v)
im.save(Path(__file__).with_name('basin.webp'),quality=91,method=5)
