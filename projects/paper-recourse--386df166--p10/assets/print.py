"""Draw an original two-colour landscape print of a fictional ferry landing."""
from PIL import Image, ImageDraw
import random, math
r=random.Random(74)
W,H=1240,480
paper=(231,231,209); far=(176,186,157); middle=(125,148,126); dark=(47,77,65); ink=(34,61,53); light=(204,210,182)
im=Image.new('RGB',(W,H),paper); d=ImageDraw.Draw(im)
d.ellipse((806,51,885,130),fill=(186,86,61))
for n in range(32):
    y=r.randrange(25,167); x=r.randrange(80,W); d.line((x,y,min(W,x+r.randint(16,100)),y),fill=(214,217,194),width=1)
def ridge(points,color,base,grain):
    d.polygon(points+[(W,base),(0,base)],fill=color)
    for ((xa,ya),(xb,yb)) in zip(points,points[1:]):
        for x in range(xa,xb,3):
            y=ya+(yb-ya)*(x-xa)/(xb-xa); length=r.randint(8,34)
            d.line((x,y+r.randrange(2,6),x+length*.3,min(base,y+length)),fill=grain,width=1)
ridge([(0,186),(75,158),(161,168),(217,139),(276,142),(353,163),(431,148),(499,117),(560,96),(580,103),(626,82),(648,91),(680,113),(719,105),(760,125),(831,157),(878,144),(961,173),(1004,143),(1089,162),(1170,120),(1239,106)],far,218,(201,207,181))
ridge([(0,177),(81,146),(132,144),(185,165),(229,160),(288,183),(401,184),(478,153),(526,148),(567,155),(608,171),(679,179),(772,165),(819,168),(900,190),(1008,180),(1068,144),(1102,132),(1178,143),(1239,137)],middle,219,(159,175,149))
# A low, inhabited north bank, its roofs and poplars.
for x in range(0,W,3):
    h=r.randint(1,7)+12*max(0,math.sin(x/78))
    d.polygon([(x-4,209),(x,209-h),(x+4,210)],fill=dark)
for x,y,w in [(77,207,31),(107,208,23),(1062,208,28),(1093,206,22),(1119,207,33)]:
    d.rectangle((x,y-8,x+w,y),fill=light); d.polygon([(x-4,y-8),(x+7,y-15),(x+w-8,y-15),(x+w+4,y-8)],fill=ink)
for i in range(1950):
    y=r.randint(217,H-1); x=r.randint(0,W); length=r.uniform(3,36)*(0.6+(y-215)/290)
    d.line((x,y,x+length,y+r.choice([0,0,1])),fill=r.choice([far,light,light,(191,199,170)]),width=r.choice([1,1,1,2]))
# Working ferry, canopy, hull strakes, boatman and passenger.
x,y=476,293
def poly(points,c=ink): d.polygon([(x+a,y+b) for a,b in points],fill=c)
def line(points,c=ink,w=2): d.line([(x+a,y+b) for a,b in points],fill=c,width=w)
poly([(0,0),(48,7),(242,8),(283,-3),(264,13),(232,20),(35,16),(13,10)])
line([(23,7),(61,11),(229,14),(264,7)],light)
for a in (71,118,164,210): line([(a,7),(a,-32)],ink,3)
poly([(61,-31),(72,-47),(185,-48),(216,-35),(221,-30)])
for a in range(75,197,5): line([(a,-45),(a+7,-33)],middle,1)
line([(58,-29),(219,-29)],light)
for a in (94,133,151,181):
    d.ellipse((x+a-3,y-16,x+a+3,y-10),fill=dark);poly([(a-3,-10),(a+2,-11),(a+6,4),(a-7,4)],dark)
d.ellipse((x+34,y-32,x+42,y-24),fill=ink);poly([(34,-24),(42,-24),(47,-7),(38,-5)])
line([(38,-6),(34,5)],ink,4);line([(44,-6),(48,6)],ink,4);line([(36,-21),(29,-12),(18,-9)],ink,3);line([(-6,24),(36,-22)],ink,3)
# Forebank with crooked boarding jetty and bollards.
d.polygon([(0,430),(79,419),(159,402),(242,394),(331,382),(406,386),(352,409),(269,423),(198,451),(120,480),(0,480)],fill=dark)
for i in range(650):
    x1=r.randint(0,391); y1=426-x1*.10+r.randint(-3,43)
    if y1<H and im.getpixel((x1,y1))==dark: d.line((x1,y1,x1+r.randint(1,7),y1+1),fill=middle)
d.polygon([(220,404),(403,344),(443,347),(276,413)],fill=ink)
for i in range(18):
    a=i/19; d.line((226+181*a,402-58*a,265+173*a,409-61*a),fill=middle,width=2)
for a,b in [(327,360),(402,335),(261,381)]: d.rectangle((a,b,a+5,b+35),fill=ink)
for i in range(79):
    x=r.choice([r.randint(0,120),r.randint(1150,1238)]); y=H-r.randrange(0,12); h=r.randrange(26,103)
    dx=r.randrange(-26,10); d.line((x,y,x+dx,y-h),fill=dark,width=2)
    d.line((x+dx,y-h,x+dx-4,y-h-8),fill=dark,width=3)
for i in range(27000):
    a=r.randrange(W);b=r.randrange(H);v=r.choice([-12,-6,5,13]);p=im.getpixel((a,b));d.point((a,b),fill=tuple(max(0,min(255,c+v)) for c in p))
im.save('assets/ferry.webp',quality=90,method=6)
