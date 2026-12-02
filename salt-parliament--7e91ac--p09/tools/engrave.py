"""Draw an original two-ink relief-print of the salt harbour. Pillow, offline."""
from PIL import Image, ImageDraw
from math import sin, cos, pi
from random import Random
from pathlib import Path

r=Random(1703)
W,H=1000,410
water='#233f42'
sky='#e4d8bb'
light='#d1c2a0'
img=Image.new('RGB',(W,H),sky)
d=ImageDraw.Draw(img)
def line(points, fill=water, width=2):
    d.line(points,fill=fill,width=width)
def poly(points,fill=water):
    d.polygon(points,fill=fill)
def hatch_polygon(points, base=water, ink=light, gap=6, slant=22):
    mask=Image.new('1',(W,H))
    ImageDraw.Draw(mask).polygon(points,fill=1)
    texture=Image.new('RGB',(W,H),base)
    td=ImageDraw.Draw(texture)
    ylo=min(y for x,y in points); yhi=max(y for x,y in points)
    xlo=min(x for x,y in points); xhi=max(x for x,y in points)
    for x in range(xlo-slant,xhi+slant,gap):
        td.line([(x,yhi),(x+slant,ylo)],fill=ink,width=1)
    img.paste(texture,(0,0),mask)
    line(points+[points[0]],water,2)
# Horizontal cuts leave holes in the sky around a pale, low winter sun.
for y in range(3,250,4):
    for x in range(-50,W,70):
        dx=x+r.randrange(-20,20); ln=r.randrange(9,62)
        if (dx-765)**2+(y-76)**2>39**2:
            line([(dx,y),(dx+ln,y+r.choice([-1,0,0,1]))],'#c2b799',1)
for level,col in [(147,'#b3b49c'),(173,'#949d89'),(184,'#7a8d7e')]:
    hills=[(x,level+13*sin(x/63)+9*cos(x/40+level)+r.randrange(-3,3)) for x in range(-4,1008,6)]
    poly(hills+[(W,251),(0,251)],col)
for x in range(0,1000,11):
    ht=r.randrange(4,14); y=210+int(6*sin(x/65)); d.rectangle((x,y-ht,x+9,y+8),fill='#718479')
# Reflections vary in length; foreground lines reflect the tide.
d.rectangle((0,222,W,H),fill=water)
for y in range(223,H,3):
    for _ in range(40):
        x=r.randrange(-25,W); l=r.randrange(3,9+int((y-218)/4))
        line([(x,y),(x+l//2,y-1),(x+l,y)],r.choice([light,'#829285','#667d71']),1)
def house(x,y,w,h):
    body=[(x,y),(x,y-h),(x+w*.29,y-h-10),(x+w,y-h-7),(x+w,y-2)]
    hatch_polygon(body,sky,water,5,4)
    poly([(x-3,y-h),(x+w*.28,y-h-18),(x+w*.66,y-h-19),(x+w+2,y-h-7),(x+w*.28,y-h-6)])
    for a in (.22,.55,.77):
        d.rectangle((x+w*a,y-h*.64,x+w*a+3,y-h*.38),fill=water)
for x in range(657,1000,24):
    house(x,222-r.randrange(0,6),r.randrange(24,43),r.randrange(12,31))
# Lighthouse taper, lantern room, and stone plinth.
for offset in [0]:
    x=836; y=209
    hatch_polygon([(x-14,y),(x-7,y-107),(x+5,y-107),(x+13,y)],sky,water,4,4)
    for i in range(5):
        iy=y-12-i*17; line([(x-10+i,iy),(x+10-i,iy-1)],water,2)
    d.rectangle((x-10,y-121,x+9,y-108),fill=water)
    for i in [-6,0,6]: line([(x+i,y-120),(x+i,y-111)],sky,2)
    poly([(x-13,y-121),(x,y-132),(x+13,y-121)])
    line([(x,y-133),(x,y-143)],width=2)
    poly([(x-20,y),(x+23,y-1),(x+33,y+7),(x-25,y+9)])
def ship(x,y,k,rig=1):
    def pts(seq): return [(int(x+a*k),int(y+b*k)) for a,b in seq]
    def rope(p,color=water,width=1): line(pts(p),color,max(1,round(width*k)))
    def sail(p): hatch_polygon(pts(p),sky,water,max(4,int(7*k)),round(17*k))
    for mx,my,lean in [(0,-123,1),(-52,-91,-1)]:
        rope([(mx,0),(mx+4,my)],width=3)
        rope([(mx+4,my),(mx-52,-4)],width=1)
        rope([(mx+4,my),(mx+48,-5)],width=1)
        if lean==1:
            sail([(mx+8,my+13),(mx+14,my+28),(mx+50,-25),(mx+15,-12),(mx+8,-15)])
            sail([(mx,my+20),(mx-40,-32),(mx-4,-24)])
        else:
            sail([(mx+4,my+13),(mx-28,-35),(mx-4,-28)])
        rope([(mx+4,my),(mx+17,my-2),(mx+9,my+2),(mx+4,my+1)],width=2)
    poly(pts([(-92,-13),(-60,-5),(44,-8),(80,-20),(62,-2),(40,7),(-62,8)]))
    rope([(-67,2),(40,0),(66,-8)],light,2)
    for px in range(-52,42,7): rope([(px,3),(px+2,6)],light)
    rope([(54,-12),(94,-29)],width=2)
ship(430,225,.48); ship(592,261,.91); ship(222,320,1.82)
# Foreground wharf, thick pilings, handrail and salt sacks.
hatch_polygon([(761,332),(982,259),(1000,259),(1000,345),(817,395),(746,394)],water,light,9,14)
for px,py in [(743,374),(819,346),(927,311),(992,292)]:
    d.rectangle((px,py-35,px+8,py+47),fill=water)
    line([(px+2,py-32),(px+2,py+34)],light,2)
line([(743,339),(992,255)],water,4)
for x,y in [(849,333),(873,323),(898,316),(861,315),(890,309)]:
    hatch_polygon([(x-12,y),(x-9,y-12),(x-4,y-16),(x+6,y-15),(x+12,y-4),(x+11,y)],sky,water,4,3)
# Gulls and scratches soften the register of the relief print.
for x,y in [(392,68),(416,81),(463,53),(630,77),(660,64),(694,72)]:
    line([(x-7,y-2),(x-2,y),(x,y+3),(x+2,y),(x+7,y-2)],width=2)
for _ in range(6000):
    x,y=r.randrange(W),r.randrange(H)
    if img.getpixel((x,y))==(35,63,66) and r.random()<.55: d.point((x,y),fill='#718075')
img.save(Path(__file__).resolve().parents[1]/'assets'/'harbour.png',optimize=True)
