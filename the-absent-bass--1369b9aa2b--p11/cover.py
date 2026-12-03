"""Draw the original three-chair relief print at 2× resolution."""
from PIL import Image,ImageDraw
import math,random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
W,H=960,540
paper=(245,240,225); charcoal=(66,58,49); green=(36,91,77); rust=(164,62,40)
im=Image.new('RGB',(W,H),paper)
p=ImageDraw.Draw(im)
def line(pts,ink,width=3):
    p.line(pts,fill=ink,width=width,joint='curve')
def dash(a,b,ink,width=3):
    dx,dy=b[0]-a[0],b[1]-a[1]
    n=max(1,round(math.hypot(dx,dy)/10))
    for j in range(n):
        v,w=j/n,(j+.49)/n
        line([(a[0]+dx*v,a[1]+dy*v),(a[0]+dx*w,a[1]+dy*w)],ink,width)
def draw_chair(x,y,s,mirror,ghost,ink):
    def at(pt): return (int(x+s*mirror*pt[0]),int(y+s*pt[1]))
    def path(pts,width=9):
        points=list(map(at,pts))
        if ghost:
            for a,b in zip(points,points[1:]): dash(a,b,ink,2)
        else: line(points,ink,round(width*s))
    def shape(pts):
        points=list(map(at,pts))
        if ghost: path(pts+[pts[0]])
        else: p.polygon(points,fill=ink)
    # Two rear uprights, slatted curved back, four splayed feet and a braced seat.
    path([(-57,-168),(-45,-91),(-33,-7),(-43,88)])
    path([(17,-188),(31,-40),(21,63)])
    path([(-30,2),(30,-23),(79,-3),(66,101)])
    path([(79,-3),(92,93)])
    path([(-28,-2),(-5,107)])
    path([(-13,57),(72,36)],5)
    path([(27,30),(84,51)],5)
    shape([(-61,-164),(16,-189),(19,-174),(-60,-148)])
    shape([(-57,-137),(20,-162),(23,-148),(-54,-126)])
    shape([(-52,-111),(23,-136),(26,-124),(-50,-102)])
    shape([(-42,-20),(29,-45),(84,-18),(76,-3),(3,19),(-42,-8)])
    if not ghost:
        for j in range(11):
            path_color=paper
            a=at((-36+j*5,-14+j*2.2));b=at((28+j*4,-36+j*1.7))
            line([a,b],path_color,2)
# Soft floor markings and gestural sound trails use the same two inks.
for ix,(cx,cy,ink,flip) in enumerate([(254,254,green,1),(718,220,rust,-1)]):
    for k in range(6):
        pts=[]
        for step in range(220):
            u=step/219
            xx=cx+flip*(20+u*160)
            yy=cy-155+24*k-65*math.sin(u*math.pi)+math.sin(u*10+ix*.9)*12*math.sin(u*math.pi)
            pts.append((xx,yy))
        line(pts,tuple(int(c*.55+v*.45) for c,v in zip(ink,paper)),2)
for k in range(13):
    y=396+k*6
    line([(123+k*4,y),(808-k*10,y-12)],(223,215,195),1)
draw_chair(495,310,.72,1,True,(111,103,85))
draw_chair(247,345,1.16,1,False,green)
draw_chair(746,318,1.11,-1,False,rust)
rng=random.Random(25)
for _ in range(13000):
    x,y=rng.randrange(W),rng.randrange(H)
    color=im.getpixel((x,y))
    tone=rng.uniform(.08,.29)
    dest=paper if color!=paper else (190,169,137)
    p.point((x,y),fill=tuple(round(a*(1-tone)+b*tone) for a,b in zip(color,dest)))
im.save(ROOT/'cover.webp',quality=90,method=6)
