"""Render the original fictional palace as a limited-palette pixel engraving."""
from PIL import Image, ImageDraw
import random
from pathlib import Path
r=random.Random(581)
im=Image.new('RGB',(540,145),'#271a2a')
d=ImageDraw.Draw(im)
def rect(x,y,w,h,c): d.rectangle((x,y,x+w-1,y+h-1),fill=c)
def line(a,b,c): d.line([a,b],fill=c)
sky='#271a2a'; far='#483043'; shadow='#412537'; front='#6f3b45'; light='#bb745f'; gold='#edb77d'; night='#32202e'
for _ in range(145):
    x=r.randint(80,539); y=r.randint(3,102)
    if r.random() < (x-70)/490: rect(x,y,1,1,r.choice([far,'#80515a',light]))
# Fine horizontal engraved clouds crossing an ochre sun, at right of centre.
for y in range(13,88):
    rad=37; chord=int((rad**2-(y-50)**2)**0.5)
    line((342-chord,y),(342+chord,y), gold if y<57 else '#d89371')
    if y>62 and y%4==0: line((304,y),(381,y),sky)
for _ in range(18):
    x=r.randint(225,503);y=r.randint(16,78);line((x,y),(x+r.randint(5,24),y),far)
# Distant stepped ridge, skyline and city wall.
mount=[(30,145),(139,110),(165,116),(208,82),(235,98),(282,61),(319,92),(361,74),(405,88),(441,64),(486,88),(540,57),(540,145)]
d.polygon(mount,fill=far)
for i in range(80):
    x=r.randrange(145,540); y=r.randrange(98,139); line((x,y),(x+2,y),shadow)
for x in range(152,540,4):
    y=111+r.randrange(-3,8)
    rect(x,y,4,145-y,shadow)
def arch(x,y,w,h,c):
    half=w//2
    d.polygon([(x,y+h),(x,y+half),(x+2,y+3),(x+half,y),(x+w-3,y+3),(x+w-1,y+half),(x+w-1,y+h)],fill=c)
def tower(x,base,w,h,body,edge):
    y=base-h
    rect(x,y,w,h,body);rect(x+1,y,1,h,edge)
    rect(x-2,y-3,w+4,4,body);line((x-2,y-3),(x+w+1,y-3),edge)
    for a in range(x-1,x+w+1,4): rect(a,y-6,2,4,body);rect(a,y-6,2,1,edge)
    for a in range(x+3,x+w-2,6): arch(a,y+5,3,9,night)
    for j in range(8): 
        a=r.randrange(x+1,x+w-2);b=r.randrange(y+11,base);rect(a,b,2,1,edge if j%3==0 else shadow)
def dome(x,y,rad,body,edge):
    d.pieslice((x-rad,y-rad,x+rad,y+rad),180,360,fill=body)
    d.arc((x-rad,y-rad,x+rad,y+rad),184,266,fill=edge,width=1)
    d.polygon([(x-6,y-rad+2),(x,y-rad-5),(x+6,y-rad+2)],fill=body)
    line((x,y-rad-9),(x,y-rad-4),edge);rect(x-1,y-rad-8,3,1,edge)
    rect(x-rad-2,y,rad*2+5,3,body);line((x-rad-2,y),(x+rad+2,y),edge)
def minaret(x,b,y,w,body,edge):
    rect(x-w//2,y,w,b-y,body);line((x-w//2,y),(x-w//2,b-1),edge)
    for yy in [y+9,y+36]:
        rect(x-w//2-2,yy,w+4,3,body);line((x-w//2-2,yy),(x+w//2+1,yy),edge)
    dome(x,y,max(3,w//2),body,edge)
    if w>5: arch(x-1,y+3,3,6,night)
def terrace(x,y,w,h,n,body,edge):
    rect(x,y,w,h,body)
    rect(x-2,y-3,w+4,3,body);line((x-2,y-3),(x+w+1,y-3),edge)
    step=w//n
    for i in range(n):
        arch(x+i*step+2,y+4,step-4,max(h-5,5),night)
        line((x+i*step+1,y+9),(x+i*step+1,y+h-1),edge)
        rect(x+i*step,y+9,3,1,edge)
for x,y,w in [(172,104,25),(202,94,14),(225,101,32),(468,85,26),(513,83,37)]:
    tower(x,140,w,140-y,front,'#996164')
terrace(249,95,66,40,7,front,'#9e5d59')
minaret(240,141,59,7,front,light);minaret(311,144,46,7,front,light)
tower(269,141,29,72,front,light);dome(283,66,17,front,light)
terrace(337,105,94,40,7,front,light)
tower(366,141,36,64,front,light);dome(384,74,22,front,gold)
tower(408,141,25,51,front,light);dome(420,86,13,front,light)
minaret(333,145,31,9,front,light);minaret(442,145,47,8,front,light)
# Near silhouette: fretted balcony and two tall towers.
tower(451,145,33,58,night,light); dome(467,84,18,night,light)
minaret(491,145,24,10,night,light)
tower(505,145,33,48,night,light)
terrace(288,126,124,22,10,shadow,light)
terrace(405,124,134,24,12,night,light)
for x in range(80,540):
    y=int(146-(x/540)*10)+r.choice([0,0,1,2]);line((x,y),(x,145),night)
# Translucent transition rendered as spatial dithering for a pixel print.
for x in range(210):
    alpha=max(0,(x-35)/175)
    for y in range(145):
        if r.random()>alpha: im.putpixel((x,y),(39,26,42))
im.save(Path(__file__).resolve().parents[1]/'palace.png',optimize=True)
