"""Draw the orchard as a small edition of flat colour, engraved countryside prints."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

S=2
w,h=820,210
im=Image.new('RGB',(w*S,h*S),'#f5edcf')
d=ImageDraw.Draw(im)
rng=random.Random(641)

def polygon(pts,color):
    d.polygon([(round(x*S),round(y*S)) for x,y in pts],fill=color)
def line(pts,color,weight=1):
    d.line([(round(x*S),round(y*S)) for x,y in pts],fill=color,width=max(1,round(weight*S)))
def ellipse(x,y,rx,ry,color):
    d.ellipse((int((x-rx)*S),int((y-ry)*S),int((x+rx)*S),int((y+ry)*S)),fill=color)
def hill(fn,color):
    polygon([(x,fn(x)) for x in range(-2,w+4,3)]+[(w,h),(0,h)],color)
ellipse(557,68,48,48,'#eab76b')
for j in range(7):
    y=70+j*6
    dx=math.sqrt(max(1,48**2-(y-68)**2))
    line([(557-dx,y),(557+dx,y)],'#f3d195',.6+j*.12)
def far(x):return 115+12*math.sin(x/84)+7*math.cos(x/43)
def mid(x):return 136+17*math.sin(x/110-0.5)
def field(x):return 147+23*math.sin(x/135+0.2)
hill(far,'#c3c69a')
for x in range(-2,w+2,4):
    ht=rng.uniform(1,5); y=far(x)
    polygon([(x-2,y+2),(x,y-ht),(x+3,y+2)],'#acb78b')
hill(mid,'#819b77')
hill(field,'#d6c584')
for i in range(36):
    pts=[]
    for z in range(75):
        t=z/74; x=368+(i-13)*(6+20*t*t)+110*t; y=field(368+(i-13)*6)+t*(110+11*math.sin(i/3))
        pts.append((x,y))
    line(pts,'#a5945f',1.2)
    line([(x+2,y) for x,y in pts],'#f1dfac',1.2)

def tree(x,y,s,kind=0):
    trunk='#394f42'; dark=['#375746','#284f40','#46644d'][kind%3]
    light=['#758a5b','#5e7853','#8a9a66'][kind%3]
    def pt(a,b):return (x+a*s,y+b*s)
    polygon([pt(-1.8,0),pt(-.7,-12),pt(-5.3,-20),pt(-3.8,-21),pt(.6,-15),pt(4.8,-21),pt(5.7,-20),pt(1.5,-11),pt(1.8,0)],trunk)
    lobes=[(-6.9,-19.5,6,4.2),(-8,-25,6.8,5.8),(-4.5,-29,7,6),(2,-31,7.7,7),(7.7,-27,7,6.5),(10,-21,6,5),(3,-20,10,5)]
    for a,b,c,e in lobes:
        ellipse(*pt(a,b),c*s,e*s,dark)
    for _ in range(round(18+8*s)):
        a=rng.uniform(-11,12); b=rng.uniform(-35,-18.5)
        if ((a-1)/13)**2+((b+26)/10)**2>1:continue
        k=rng.uniform(1.5,3.6)
        line([pt(a,b),pt(a+k*.4,b-.8),pt(a+k,b-.85)],light,rng.uniform(.3,.85)*s)
    line([pt(-4,-19),pt(0,-14),pt(5,-19)],light,.5*s)

for r in range(5):
    for i in range(7):
        x=360+i*(20+6*r)+r*11; y=field(360+i*20)+6+r*12+3*math.sin(i/2)
        tree(x,y,.25+r*.115,(r+i)%3)
def fg(x):return 208-66*math.exp(-(x/160)**2)-75*math.exp(-((x-850)/180)**2)
hill(fg,'#788253')
for i in range(3):
    for x in range(-20,245,17):
        y=fg(x)+6+13*i
        tree(x+i*6,y,.42+.18*i,(x+i)%3)
for x,y,s in [(628,171,.68),(655,170,.68),(692,164,.85),(725,154,.85),(760,155,.95),(800,154,1.1),(633,205,1.0),(680,198,1.15),(735,187,1.25),(796,177,1.42),(846,168,1.6),(775,218,1.75),(831,206,2.05)]:
    tree(x,y,s)
for x,y,s in [(797,146,3.55),(712,143,2.55)]:
    tree(x,y,s,1)
for x,y,s in [(340,45,1),(353,40,.62),(326,48,.6),(621,45,.9)]:
    line([(x-4*s,y-2*s),(x,y),(x+4*s,y-3*s)],'#6d795a',.8)
# Soften the print fade into the cream paper at the left edge.
paper=(245,237,207)
px=im.load()
for x in range(140*S):
    a=min(1,x/(140*S))**.85
    for y in range(h*S):
        px[x,y]=tuple(round(p*(1-a)+q*a) for p,q in zip(paper,px[x,y]))
im.resize((w*2,h*2),Image.Resampling.LANCZOS).save(Path(__file__).with_name('orchard.webp'),quality=89,method=6)
