"""Paint the fictional saltworks from affine field geometry and seeded texture."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math, random
import numpy as np
random.seed(17)
W,H=1400,690
im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im)
rng=np.random.default_rng(46)
def field(u,v):
    return (round(250+u*1.02+v*.25),round(102-u*.24+v*.89))
def poly(p,c,outline=None,width=1):
    d.polygon([field(a,b) for a,b in p],fill=c)
    if outline:d.line([field(a,b) for a,b in p+[p[0]]],fill=outline,width=width,joint='curve')
def line(p,c,w=1):d.line([field(a,b) for a,b in p],fill=c,width=w,joint='curve')
def tone(c,z):return tuple(min(255,max(0,round(a+z))) for a in c)
def coast(v):return -70+30*math.sin(v/76)+17*math.cos(v/42)+8*math.sin(v/15)+5*math.cos(v/7)
def shore(offset):
    return [(coast(v)+offset,v) for v in range(-350,1005,4)]
d.rectangle((0,0,W,H),fill=(30,88,85))
for off in range(110,-1,-2):
    c=tone((66,128,115),-off*.46)
    line(shore(-off),c,4)
for _ in range(9500):
    v=random.uniform(-350,1000);u=coast(v)-random.uniform(5,650);l=random.uniform(2,27)
    line([(u,v),(u+l,v-random.uniform(0,4))],tone((95,149,135),random.uniform(-35,20)),1)
poly(shore(0)+[(1600,1000),(1600,-350)],(185,183,145))
line(shore(0),(201,203,164),7)
for _ in range(12500):
    v=random.uniform(-300,1000);u=coast(v)+random.uniform(1,95)
    x,y=field(u,v);r=random.choice([1,2,3,4])
    d.ellipse((x,y,x+r*1.7,y+r),fill=tone(random.choice([(110,121,82),(142,147,98),(178,170,124),(201,190,144)]),random.uniform(-10,10)))
def basin(u0,v0,u1,v1,color,sub=1):
    # Hand-set corners keep the slim earthen walls between fields irregular.
    p=[(u0+3,v0+4),(u1-4,v0),(u1,v1-5),(u0,v1)]
    poly(p,color,(217,204,164),7)
    line([p[0],p[1],p[2]],tone(color,-24),3)
    for _ in range(int((u1-u0)*(v1-v0)/125)):
        u=random.uniform(u0+6,u1-8);v=random.uniform(v0+6,v1-7);m=random.uniform(1,12)
        line([(u,v),(min(u+m,u1-6),v)],tone(color,random.uniform(-9,11)))
    for j in range(1,sub):
        u=u0+(u1-u0)*j/sub+random.uniform(-3,3)
        line([(u,v0+3),(u-1,v1-4)],(204,190,151),5)
        line([(u+2,v0+4),(u+1,v1-4)],tone(color,-18),2)
    # A thin high-water mark sits just below the retaining ledge.
    line([(u0+4,v1-5),(u1-4,v1-8)],tone(color,19),2)
for i in range(7):
    for j in range(9):
        u0=24+i*199;v0=-385+j*135
        base=random.choice([(144,161,127),(166,168,118),(164,175,145),(128,155,138),(198,164,124),(183,149,107),(172,177,138),(196,180,146)])
        basin(u0,v0,u0+193,v0+128,base,random.choice([1,1,2,3]))
# Working groups read in the same order as the concentration process.
basin(24,137,328,370,(86,143,120),1)
basin(337,106,636,370,(194,153,88),2)
basin(646,106,934,370,(179,107,88),3)
# Secondary beds are related to their adjacent working unit.
for u1,u2,c,s in [(24,328,(119,160,126),2),(337,636,(190,169,110),3),(646,934,(192,131,108),4)]:
    basin(u1,379,u2,524,c,s);basin(u1,534,u2,665,tone(c,5),s)
for i,c in enumerate([(119,154,123),(148,159,113),(165,166,117),(194,165,118),(179,145,101),(181,141,111)]):
    basin(24+i*153,-12,170+i*153,99,c,random.choice([1,2]))
for j in range(4):
    v=144+j*54
    line([(652,v),(928,v)],(213,170,137),3)
for j in range(10):
    v=120+j*23+random.uniform(-3,3)
    line([(891,v),(923,v)],(223,186,161),1)
# Sluice channels and footbridges.
for u in (332,641,939):
    line([(u,-250),(u,810)],(146,144,112),8)
    line([(u+1,-250),(u+1,810)],(102,128,112),3)
for v in (104,375,530):
    line([(21,v),(1130,v)],(222,202,157),6)
    for u in (332,641,939):
        line([(u-7,v),(u+8,v)],(103,94,74),8)
        line([(u-9,v-4),(u+9,v-4)],(176,156,118),3)
# Evaporation fringe, salt heaps and a small drying shed.
for j in range(16):
    u=662+j*17;v=369+2*math.sin(j)
    x,y=field(u,v); sz=random.randint(4,10)
    d.polygon([(x-sz,y+2),(x,y-sz),(x+sz*1.5,y+2)],fill=(230,215,178))
    d.polygon([(x,y-sz),(x+sz*1.5,y+2),(x+2,y)],fill=(165,150,119))
for u,v in [(960,376),(983,378),(959,410),(296,100)]:
    poly([(u+7,v+8),(u+35,v+8),(u+35,v+30),(u+7,v+30)],(126,126,94))
    poly([(u,v),(u+30,v),(u+30,v+17),(u,v+17)],(223,207,171))
    poly([(u,v),(u+30,v),(u+30,v+8),(u,v+8)],(157,144,111))
# Printed aerial grain at three scales.
arr=np.asarray(im,dtype=float)
def noise(scale):
    tiny=rng.normal(128,31,(max(2,H//scale),max(2,W//scale))).clip(0,255).astype('uint8')
    return np.asarray(Image.fromarray(tiny).resize((W,H),Image.Resampling.BICUBIC),dtype=float)-128
texture=noise(120)*.29+noise(32)*.16+noise(8)*.10+rng.normal(0,3.5,(H,W))
final=Image.fromarray(np.clip(arr+texture[:,:,None],0,255).astype('uint8'))
final.save(Path(__file__).with_name('saltworks.webp'),quality=88,method=6)
