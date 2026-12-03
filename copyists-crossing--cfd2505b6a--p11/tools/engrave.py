"""Original line engraving of the fictional Liu-jin floodgate."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw
rng = random.Random(183)
w,h=940,360
bg='#193d3d'; dim='#51736b'; paper='#c7c7a5'; warm='#e6ad6d'; shade='#799082'
im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im)
def line(points,fill=paper,width=2): d.line(points, fill=fill, width=width, joint='curve')
def poly(points,fill=bg,stroke=paper,width=2):
    d.polygon(points, fill=fill);line(points+[points[0]],stroke,width)
def pillar(x,y,wide,high):
    poly([(x,y),(x+wide,y-5),(x+wide,y+high),(x,y+high+5)],bg,shade)
    for k in range(4,int(wide),6): line([(x+k,y),(x+k,y+high)],dim,1)
for dy in range(-44,44,3):
    dx=math.sqrt(44**2-dy**2);line([(685-dx,76+dy),(685+dx,76+dy)],warm,2)
for j in range(3):
    ridge=[(x,156+j*19+math.sin(x/57+j)*15+math.cos(x/113+j)*20+rng.uniform(-2,2)) for x in range(20,950,6)]
    line(ridge,dim,1)
    for x,y in ridge[::2]:line([(x,y+3),(x-7,y+10)],dim,1)
for i in range(95):
    x=rng.randrange(70,945);y=rng.randrange(185,357)
    line([(x,y),(x+rng.randrange(8,55),y-2)],dim,1)
arch=[(x,199-42*math.sin(math.pi*(x-220)/530)+18*(x-220)/530) for x in range(220,751,2)]
bottom=[]
for x in range(750,219,-2):
    arc=0
    for center,rad in [(318,42),(445,62),(593,56),(703,25)]:
        if abs(x-center)<rad:
            arc=max(arc, math.sqrt(rad**2-(x-center)**2)*1.28)
    bottom.append((x,260+0.045*(x-220)-arc))
poly(arch+bottom,bg,paper,2)
for offset in [4,8,12]:line([(x,y+offset) for x,y in arch],shade,1)
for offset in [-4,-8]:line([(x,y+offset) for x,y in bottom],shade,1)
for x in range(229,745,15):
    y=arch[(x-220)//2][1];lo=bottom[(750-x)//2][1]
    for k in range(int(y)+17,int(lo)-7,9):line([(x,k),(x+7,k-2)],dim,1)
for x in range(227,751,26):
    y=arch[(x-220)//2][1];line([(x,y-10),(x,y+1)],paper,3)
line([(x,y-9) for x,y in arch],shade,1)
for x,y in [(385,128),(437,126),(503,129),(567,132)]:pillar(x,y,9,int(174-y))
poly([(375,133),(494,120),(585,135),(579,142),(491,130),(377,141)],bg)
roof_top=[];roof_bottom=[]
for k in range(91):
    t=k/90
    roof_top.append((351+t*262,100-23*math.sin(2*math.pi*t)**2))
    roof_bottom.append((351+t*262,116+11*math.sin(math.pi*t)+6*t))
poly(roof_top+roof_bottom[::-1],bg,paper,3)
for i in range(0,91,2):
    x,y=roof_top[i];xx,yy=roof_bottom[i];line([(x,y+3),(xx+4*(i/90-.5),yy-2)],shade,1)
line([(x,y+5) for x,y in roof_bottom],paper,2)
for x in [350,611]:line([(x-8,94),(x,103),(x+5,102)],paper,2)
for x,y in [(407,139),(534,140)]:
    line([(x,y-8),(x,y+3)],warm,1);d.ellipse((x-5,y,x+5,y+11),outline=warm,width=2);line([(x,y+10),(x,y+15)],warm,1)
poly([(572,276),(601,279),(664,272),(652,281),(610,288),(583,285)],bg,paper,2)
line([(616,278),(633,266),(661,263)],shade)
for n in range(38):
    x=rng.randrange(184,753);y=rng.randrange(282,348);ln=rng.randrange(12,43)
    line([(x,y),(x+ln*.4,y+1),(x+ln,y-2)],shade,1)
for off in [0,6,11]:
    line([(954,75+off),(885,47+off),(829,44+off),(777,27+off),(750,24+off)],shade,2)
for i in range(26):
    x=rng.uniform(748,914);y=28+(x-748)*.22; length=rng.uniform(38,108);pts=[]
    for n in range(17):
        t=n/16;xx=x-15*math.sin(t*math.pi)-14*t;yy=y+t*length;pts.append((xx,yy))
        if n%2 and n>2:poly([(xx,yy),(xx-6,yy+6),(xx-6,yy+10)],dim,dim,1)
    line(pts,shade,1)
im.save(Path(__file__).resolve().parents[1]/'art'/'watergate.webp',quality=92)
