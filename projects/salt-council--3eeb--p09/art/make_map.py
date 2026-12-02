"""原创地图的印刷底图。全部几何为本项目绘制，坐标单位为图幅单位。"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw
R=random.Random(63491)
W,H,S=900,515,2
im=Image.new("RGB",(W*S,H*S),"#adc7b6")
d=ImageDraw.Draw(im)
def xy(p): return tuple(round(v*S) for v in p)
def line(pts,col,width=1): d.line([xy(p) for p in pts],fill=col,width=max(1,round(width*S)),joint="curve")
def poly(pts,fill,edge=None,w=1):
    d.polygon([xy(p) for p in pts],fill=fill)
    if edge:line(pts+[pts[0]],edge,w)
def ell(x,y,rx,ry,col):d.ellipse((round((x-rx)*S),round((y-ry)*S),round((x+rx)*S),round((y+ry)*S)),fill=col)
def curve(points,closed=False):
    ps=([points[-1]]+points+points[:2]) if closed else ([points[0]]+points+[points[-1]])
    out=[]
    for i in range(1,len(ps)-2):
        a,b,c,e=ps[i-1:i+3]
        for t in [n/14 for n in range(14)]:
            out.append(tuple(.5*(2*b[k]+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-e[k])*t*t+(-a[k]+3*b[k]-3*c[k]+e[k])*t**3) for k in (0,1)))
    return out+([out[0]] if closed else [points[-1]])
# Tidal contour lines and the fine engraved surface of the open water.
for i in range(3500):
    x,y=R.uniform(-20,W),R.uniform(-5,H)
    if i%6: line([(x,y),(x+R.uniform(1,6),y-.6)],R.choice(["#8ba99c","#c4d1b6","#a0baa9"]),.55)
    else:line(curve([(x,y),(x+5,y+.8),(x+11,y-.7),(x+R.uniform(14,28),y-1)]),"#87a99e",.7)
shore=[(-60,92),(33,71),(107,77),(177,55),(226,24),(294,18),(350,-28),(612,-44),(665,6),(749,17),(799,41),(822,82),(853,123),(837,162),(798,189),(797,213),(852,252),(854,292),(800,304),(770,339),(737,355),(736,394),(686,410),(662,442),(592,447),(534,469),(451,464),(391,493),(336,478),(293,453),(245,459),(200,431),(160,404),(90,400),(35,365),(-62,365)]
coast=curve(shore,True)
for w,c in [(83,"#a4bdac"),(79,"#b3c5af"),(63,"#91af9e"),(60,"#b7c9b3"),(43,"#9eb5a1"),(40,"#c1cbb2"),(23,"#93ac9d"),(20,"#cdd3b5"),(8,"#8a9c87")]:line(coast,c,w)
poly(coast,"#d8ccae","#777f6b",1.2)
# Sand textures restricted to the island.
mask=Image.new("1",im.size);ImageDraw.Draw(mask).polygon([xy(p) for p in coast],fill=1)
for i in range(17000):
    x=R.uniform(0,W-1);y=R.uniform(0,H-1)
    if mask.getpixel(xy((x,y))):
        line([(x,y),(x+R.uniform(.35,3),y-R.uniform(0,1))],R.choice(["#c0b997","#b7af91","#e7dcc2","#c7b898"]),.45)
def pond(corners,n,m,palette):
    # Build a continuous warped bank, narrow hand-inked levees and inset waterlines.
    def loc(u,v):
        tl,tr,br,bl=corners
        return ((1-v)*((1-u)*tl[0]+u*tr[0])+v*((1-u)*bl[0]+u*br[0]),(1-v)*((1-u)*tl[1]+u*tr[1])+v*((1-u)*bl[1]+u*br[1]))
    poly(corners,"#d4cbb0","#777962",2.6)
    xs=[0]+[i/n+R.uniform(-.028,.028) for i in range(1,n)]+[1]
    ys=[0]+[i/m+R.uniform(-.018,.018) for i in range(1,m)]+[1]
    for a in range(n):
        for b in range(m):
            u0,u1=xs[a]+.009,xs[a+1]-.009;v0,v1=ys[b]+.016,ys[b+1]-.016
            quad=[loc(u0,v0),loc(u1,v0),loc(u1,v1),loc(u0,v1)]
            poly(quad,R.choice(palette),"#727e70",1.2)
            line([loc(u0+.008,v1-.02),loc(u0+.008,v0+.02),loc(u1-.006,v0+.02)],"#e2dcc2",1.2)
            for _ in range(20):
                u=R.uniform(u0+.006,u1-.02);v=R.uniform(v0+.02,v1-.02)
                line([loc(u,v),loc(min(u1,u+R.uniform(.003,.022)),v)],R.choice(["#e0d8b9","#9aa391"]),.6)
    for i in range(n+1):
        for j in (0,m):
            x,y=loc(xs[i],ys[j]); line([(x,y),(x,y-3)],"#636e60",.9)
pond([(76,106),(356,24),(422,111),(128,212)],5,3,["#adc2aa","#b3c6ac","#c6cdb5","#a3bdac","#d0cdb0"])
pond([(141,222),(426,123),(468,188),(184,290)],6,2,["#d1cdad","#b6c5a3","#b0bd9f","#c9c8aa"])
pond([(408,34),(630,2),(728,108),(478,167)],5,3,["#d29376","#dba18b","#ca8877","#dbab8c","#e0b391"])
pond([(500,180),(748,121),(796,183),(556,245)],6,2,["#dcaf8f","#cb9581","#d4a68c","#c58d78"])
pond([(498,267),(738,199),(791,262),(552,337)],5,3,["#72a49b","#8bb5a7","#8baea1","#a1bcaa"])
pond([(563,350),(745,294),(684,384),(589,418)],4,2,["#a1b7a1","#97b4a0","#b3c2a8"])
pond([(207,304),(458,216),(521,306),(267,403)],6,3,["#b7b893","#c4bea0","#b0b49a","#bfc19d"])
pond([(291,410),(527,321),(559,410),(377,453)],5,2,["#a6b29b","#c3bc97","#b6ba93"])
# Navigable channel with an irregular double bank and trestles.
channel=curve([(-20,273),(100,255),(182,300),(309,253),(453,203),(515,246),(554,300),(569,365),(576,417),(589,458),(626,512)])
for w,c in [(11,"#a59c7f"),(8,"#e3d8b7"),(5,"#76948a"),(3,"#a3baaa")]:line(channel,c,w)
def bridge(x,y):
    line([(x-8,y+4),(x+9,y-4)],"#585f52",5)
    line([(x-8,y+3),(x+9,y-5)],"#d6c7a4",2)
for pos in [(390,224),(537,271),(576,405)]:bridge(*pos)
def hut(x,y,s=1):
    def p(points):return [(x+i*s,y+j*s) for i,j in points]
    poly(p([(-9,-2),(2,-6),(9,-1),(-2,3)]),"#797c6b")
    poly(p([(-9,-3),(-9,2),(-2,6),(-2,0)]),"#cbbda2","#6e6f60",.6)
    poly(p([(-2,0),(9,-3),(9,2),(-2,6)]),"#b3a68c","#6e6f60",.6)
    poly(p([(-11,-3),(-7,-10),(4,-14),(11,-5),(-2,0)]),"#8b6554","#686052",1)
    line(p([(-7,-10),(-2,-1),(11,-5)]),"#c58f71",1.6)
def stack(x,y,s):
    poly([(x-13*s,y+2*s),(x-2*s,y-14*s),(x+15*s,y+1*s),(x+3*s,y+4*s)],"#f3e7c9","#9b9a82",1)
    poly([(x-2*s,y-14*s),(x+15*s,y+1*s),(x+3*s,y+4*s)],"#c7c5ab")
for c in [(135,88,1),(156,81,.8),(170,78,.55),(335,458,.9),(351,461,.7),(733,175,.7)]:stack(*c)
for x,y,s in [(80,185,1),(99,183,.8),(767,110,.8),(776,120,.7),(620,433,1),(641,429,.8),(221,422,.7)]:hut(x,y,s)
def windmill(x,y):
    poly([(x-8,y),(x+8,y-2),(x+3,y-32),(x-4,y-32)],"#d1bc99","#747867",1.1)
    poly([(x-7,y-32),(x,y-41),(x+6,y-32)],"#885e4f","#646958",1)
    for a in (.5,2.07,3.64,5.21):
        dx,dy=math.cos(a),math.sin(a); px,py=-dy,dx
        pts=[(x+dx*k+px*b,y-29+dy*k+py*b) for k,b in [(4,0),(24,0),(24,4),(10,4)]]
        poly(pts,"#d5c7a8","#636e5e",.9)
        line([(x,y-29),(x+dx*25,y-29+dy*25)],"#586455",1.4)
for x,y in [(162,357),(192,365)]:windmill(x,y)
def boat(x,y,s,a):
    def p(u,v):return (x+s*(u*math.cos(a)-v*math.sin(a)),y+s*(u*math.sin(a)+v*math.cos(a)))
    poly([p(-12,0),p(-6,-3),p(7,-3),p(12,0),p(3,3),p(-5,3)],"#766c57","#4f675e",.8)
    line([p(-7,-1),p(6,0)],"#d5b996",1.5)
for b in [(804,370,1.1,-.65),(826,375,.76,-.65),(99,444,.9,.25),(61,50,.8,-.24)]:boat(*b)
# Marsh grass on unworked slips near the coast.
for x0,y0 in [(39,164),(109,319),(56,351),(245,48),(757,47),(728,370),(433,444),(303,436),(806,149)]:
    for _ in range(38):
        x=x0+R.gauss(0,11);y=y0+R.gauss(0,5);s=R.uniform(2,5)
        line([(x-2,y-s*.55),(x,y),(x+1,y-s),(x,y),(x+3,y-s*.5)],"#848a6e",.7)
# Print grain softens flat vector surfaces.
import numpy as np
a=np.asarray(im).astype(np.int16); noise=np.random.default_rng(123).normal(0,3.5,(H*S,W*S,1))
im=Image.fromarray(np.uint8(np.clip(a+noise,0,255))).resize((1350,773),Image.Resampling.LANCZOS)
im.save(Path(__file__).parent/"salt-marsh.webp",quality=88,method=6)
