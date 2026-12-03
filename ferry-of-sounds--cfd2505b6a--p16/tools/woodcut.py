"""Original deterministic river print. All contours and figures drawn here."""
from PIL import Image, ImageDraw
from math import pi, sin, cos
import random

rng = random.Random(132)
W,H = 1050,360
img = Image.new("RGB",(W,H),"#123c3d")
d = ImageDraw.Draw(img)
sea="#245453"; ink="#143b3c"; paper="#bed0ac"; mid="#779a88"; light="#e0daba"
d.rectangle((0,180,W,H), fill=sea)
for z in range(4):
    pts=[]
    for x in range(-8,W+9,4):
        y=133+16*z+(9+z*2)*sin(x/84+z*1.9)+8*sin(x/40+z*.7)+4*sin(x/17)
        pts.append((x,int(y+rng.uniform(-1.1,1.1))))
    d.polygon(pts+[(W,201+z*4),(-8,201+z*4)],fill=["#456967","#597b72","#789786","#99ae97"][z])
    d.line(pts, fill=["#69847b","#789387","#9eb19b",paper][z],width=2)
for i in range(120):
    x=rng.randint(0,W); y=rng.randint(171,186)
    if 560 < x < 785: continue
    if rng.random()<.4:
        d.line((x,y,x+2,y-rng.randint(4,16)),fill=ink,width=2)
for i in range(610):
    x=rng.randrange(W);y=rng.randrange(195,H)
    length=rng.randrange(3,22)+int((y-190)/15)
    d.line([(x,y),(x+length*.55,y-1),(x+length,y)],fill=rng.choice([ink,"#386460","#4b7369",mid]),width=1)
# Sun with cut lines; concentric registration marks on open sky.
sun=(763,71); r=34
d.ellipse((sun[0]-r,sun[1]-r,sun[0]+r,sun[1]+r),fill="#e69f6f")
for y in range(64,107,6):
    ux=int(max(0,r*r-(y-sun[1])**2)**.5)
    d.line((sun[0]-ux,y,sun[0]-ux+int(ux*.66),y),fill="#ba855f",width=1)
for x,y in [(314,65),(335,53),(491,81),(908,43),(932,49)]:
    d.line([(x-8,y-3),(x-3,y-2),(x,y+1),(x+4,y-4),(x+9,y-5)], fill=paper,width=2)
# Small communal landing at far right.
for x,y,s in [(893,157,1),(923,161,.8),(965,152,1.4)]:
    w=int(20*s);h=int(15*s)
    d.rectangle((x-w,y-h,x+w,y),fill=paper)
    d.polygon([(x-w-5,y-h),(x-7,y-h-12),(x+w-2,y-h-11),(x+w+6,y-h)],fill=ink)
    for xx in range(x-w+6,x+w,9):
        d.rectangle((xx,y-10,xx+4,y),fill=ink)
# Ferry hull, canopy and two figures.
d.polygon([(360,251),(385,255),(687,247),(748,229),(727,253),(696,267),(439,280),(395,275)],fill=ink)
d.line([(359,250),(391,257),(681,249),(749,228)],fill=light,width=5)
d.line([(405,268),(439,272),(687,260),(721,249)],fill=mid,width=2)
for x in range(427,694,13): d.line((x,263,x+7,257),fill=mid,width=1)
for x in [456,589,647]:
    d.line((x,250,x-3,204),fill=paper,width=4)
d.polygon([(433,208),(451,190),(576,181),(639,183),(671,202),(651,209),(575,205),(452,217)],fill=ink)
d.line([(434,207),(451,189),(575,181),(636,183),(671,201)],fill=light,width=3)
for x in range(453,642,6):
    top=int(189-(min(x-453,124)/18))
    d.line((x,top+2,x-10,top+17),fill=mid,width=2)
for x,y in [(489,229),(549,225)]:
    d.ellipse((x-5,y-8,x+5,y+2),fill=light)
    d.polygon([(x-5,y+1),(x+4,y),(x+11,y+18),(x-9,y+18)],fill=ink)
d.ellipse((685,196,697,210),fill=light)
d.polygon([(676,198),(691,187),(704,199)],fill=ink)
d.line([(690,209),(682,224),(680,244)],fill=light,width=5)
d.line([(686,220),(697,222),(710,213)],fill=light,width=3)
d.line([(713,193),(704,215),(676,285)],fill=light,width=3)
for x,y in [(439,284),(596,279),(472,291),(718,265),(389,281)]:
    d.line([(x,y),(x+15,y+1),(x+40,y-1)], fill=paper,width=2)
# Tall printmaker's reeds in the foreground.
for base,n in [(1025,38),(240,12),(67,32)]:
    for _ in range(n):
        x=base+rng.randrange(-40,41); endx=x+rng.randrange(-45,41); ey=rng.randrange(244,339)
        mx=x+(endx-x)*.25
        d.line([(x,361),(mx,322),(endx,ey)], fill=rng.choice([ink,"#5c8274"]),width=2)
        if rng.random()<.36: d.line([(endx,ey),(endx-3,ey-11)],fill=mid,width=4)
for _ in range(18000):
    x=rng.randrange(W);y=rng.randrange(H)
    if rng.random()<.5:
        c=img.getpixel((x,y));d.point((x,y),tuple(max(0,min(255,v+9)) for v in c))
img.save("river-print.webp",quality=88,method=6)
