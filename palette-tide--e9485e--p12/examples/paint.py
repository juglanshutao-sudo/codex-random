"""Draw the harbor from original geometry into an indexed canvas."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
W, H = 360, 202
hexes = """
101b33 182942 243951 344b61 545c74 706784 93758c bb8790
db9b93 ebb194 f4c496 fbd6a4 ffe8b7 fff0cd a06574 77536a
403b56 332f47 242c43 182736 233c49 36505b 58676c 748286
945d60 c58069 df9c76 e9ba8f b9b3a1 839598 375e69 284a56
255161 295c69 336a74 487c80 6b9694 91b3a4 527f85 316975
805e64 a77470 d4947e ecb48c f5cb98 b98273
aa665e dc8b67 fbc386 ffe6a5
""".split()
im = Image.new("P", (W, H))
im.putpalette(bytes.fromhex("".join(hexes)))
d = ImageDraw.Draw(im)
rng = random.Random(411)
# Broad layers of color along the afterglow.
layers = [(0,3),(11,4),(26,5),(42,6),(60,7),(75,8),(87,9),(99,10),(108,11)]
for y, c in layers:
    d.rectangle((0,y,W,119),fill=c)
for y, c in layers[1:]:
    for _ in range(25):
        x=rng.randrange(W)
        d.line((x,y-1,x+rng.randrange(1,10),y-1),fill=c)
d.ellipse((233,47,268,82), fill=12)
# Wind-torn clouds, broken at two levels.
for x,y,n in [(18,31,48),(46,34,71),(102,37,38),(202,19,56),(250,22,67),(279,55,80),(129,67,55),(215,72,82),(0,80,81)]:
    d.polygon([(x,y),(x+n//3,y-2),(x+n//2,y-2),(x+n//2+4,y-4),
               (x+2*n//3,y-4),(x+2*n//3+6,y-1),(x+n,y+1),(x+8,y+1)],fill=7 if y<45 else 8)
    d.line((x+8,y+2,x+n//2,y+2),fill=9)
# Distant islands, then the near dock and its warehouses.
for y, color, step, amplitude, phase in [(106,15,12,8,1),(112,16,10,6,4)]:
    ridge=[(x, int(y-amplitude*abs(math.sin(x/44+phase))-rng.randrange(0,4))) for x in range(-step,W+step,step)]
    d.polygon(ridge+[(W,122),(0,122)], fill=color)
for x in range(-8,126,9):
    top=rng.randrange(94,110); width=rng.randrange(7,15)
    d.rectangle((x,top,x+width,116),fill=17)
    if x%3==1: d.rectangle((x+2,top-5,x+4,top),fill=17)
    for wx in range(x+2,x+width-1,4):
        if rng.random()<.55: d.point((wx,top+3), fill=26)
# Three harbor cranes with trussed booms, readable in silhouette.
for x,y,h in [(17,109,30),(43,110,29),(88,109,18)]:
    d.line((x,y,x+1,y-h),fill=18,width=2)
    d.line((x-4,y,x+1,y-h+4,x+7,y),fill=18)
    d.polygon([(x-9,y-h+7),(x,y-h-1),(x+24,y-h-10),(x+20,y-h-6),(x+1,y-h+2)], fill=17)
    d.line((x+20,y-h-7,x+20,y-h+4),fill=16)
# Sea. Perspective changes row spacing, length and density of the moving crests.
d.rectangle((0,116,W,H),fill=31)
for y in range(116,H):
    if y<137 and y%3!=2: d.line((0,y,W,y),fill=30)
    if 137<=y<165 and y%5==2: d.line((0,y,W,y),fill=20)
    count=13 if y<141 else 8
    for _ in range(count):
        x=rng.randrange(-10,W); length=rng.randrange(3,10)+(y-116)//7
        for j in range(length):
            u=j/length
            d.point((x+j,y),fill=32+(int(6*u)+y//2+x//9)%8)
    width=8+(y-116)*.54
    for _ in range(5 if y<165 else 3):
        x=int(rng.gauss(250,width*.43))
        n=rng.randrange(2,6)+(y-116)//13
        for j in range(n):
            d.point((x+j,y),fill=40+(j//2+y+x//3)%6)
# Beacon and its breakwater.
d.polygon([(278,113),(299,105),(305,103),(337,106),(359,101),(359,116),(272,116)],fill=18)
d.rectangle((299,96,325,106),fill=25)
d.polygon([(296,96),(306,89),(319,90),(328,96)],fill=17)
d.rectangle((306,98,310,105),fill=17)
d.polygon([(286,106),(290,62),(299,62),(303,106)],fill=27)
d.polygon([(296,64),(299,64),(303,106),(298,106)],fill=24)
d.polygon([(288,83),(300,83),(301,89),(287,89)],fill=24)
d.rectangle((289,60,300,63),fill=17)
d.rectangle((291,53,298,59),fill=48)
d.line((292,53,292,59),fill=17)
d.line((297,53,297,59),fill=17)
d.polygon([(288,53),(294,47),(301,53)],fill=17)
d.line((294,47,294,44),fill=17)
d.rectangle((293,70,295,73),fill=17)
d.line((287,62,302,62),fill=18)
# Return ferry: bow wake, warm interior, white cabin trim and the tired skipper.
d.polygon([(71,155),(79,153),(129,152),(149,155),(139,157),(74,158)],fill=20)
d.polygon([(71,149),(79,150),(132,149),(145,145),(140,151),(132,154),(80,155)],fill=18)
d.line((73,149,133,149,144,145),fill=26,width=2)
d.rectangle((79,144,129,147),fill=27)
d.polygon([(89,144),(92,133),(114,133),(119,137),(123,144)],fill=28)
d.polygon([(94,136),(100,136),(99,141),(93,141)],fill=21)
d.rectangle((102,136,108,141),fill=47)
d.polygon([(111,136),(114,137),(117,141),(111,141)],fill=20)
d.rectangle((91,132,116,134),fill=18)
d.line((102,132,102,121),fill=17)
d.polygon([(103,121),(112,123),(103,125)],fill=25)
d.line((102,122,127,143),fill=22)
d.rectangle((83,139,85,144),fill=18); d.point((84,138),fill=26)
for i in range(7):
    x=64-i*6
    d.line((x,153+i%3,x+5,153+i%3),fill=38-i%4)
# Foreground quay, large dark cast-iron mooring cleat, ladder and hanging ropes.
d.polygon([(257,202),(360,168),(360,202)],fill=18)
d.line((254,201,359,166),fill=26,width=2)
d.line((260,201,359,169),fill=21,width=2)
for x in [309,337]:
    y=int(201-(x-254)/3)
    d.rectangle((x-3,y-5,x+3,y),fill=0);d.rectangle((x-5,y-6,x+5,y-4),fill=0)
d.line([(309,181),(312,186),(317,188),(323,187),(329,182),(337,171)],fill=0,width=2)
for x,y in [(195,45),(205,42),(209,47),(72,66)]:
    d.line([(x-3,y-1),(x,y+1),(x+3,y-2)],fill=16)
im.save(ROOT/"harbor.png", optimize=True)
