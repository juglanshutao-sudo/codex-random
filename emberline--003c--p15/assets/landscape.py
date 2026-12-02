"""Draw the original two-ink reserve panorama at publication resolution."""
from pathlib import Path
from PIL import Image, ImageDraw
import math
import random

rng = random.Random(67)
w,h=1800,400
im=Image.new('RGB',(w,h),'#eee4c8')
d=ImageDraw.Draw(im)
def ridge(points,ink):
    d.polygon([*points,(w,h),(0,h)],fill=ink)
def pine(x,y,s,ink):
    d.rectangle((x-s*.035,y-s*.54,x+s*.035,y),fill=ink)
    for width,dy in [(.22,.11),(.17,.32),(.115,.53)]:
        d.polygon([(x,y-s*(dy+.43)),(x+s*width,y-s*dy),(x+1,y-s*(dy+.055)),(x-s*width,y-s*dy)],fill=ink)
d.ellipse((1350,-42,1564,172),fill='#e5ac65')
# Deliberately leave open sky to the west for the typeset reserve name.
ridge([(0,360),(500,330),(850,275),(990,190),(1040,211),(1178,108),(1225,132),(1307,74),(1380,133),(1450,89),(1560,145),(1635,84),(1800,169)],'#b5b8a0')
ridge([(0,370),(500,339),(850,297),(1056,220),(1142,118),(1178,122),(1220,72),(1244,82),(1277,38),(1290,47),(1350,125),(1380,111),(1424,155),(1510,189),(1644,134),(1800,224)],'#718d79')
for points in [[(1030,259),(1142,118),(1107,191)],[(1142,118),(1178,122),(1220,72),(1194,119),(1148,149),(1123,168)],[(1166,172),(1244,82),(1277,38),(1256,93),(1228,122),(1224,108)],[(1277,38),(1290,47),(1350,125),(1313,100),(1291,73),(1293,89)],[(1350,125),(1380,111),(1424,155),(1397,144),(1379,123)]]:
    d.polygon(points,fill='#dce1c6')
for i in range(57):
    x=rng.randint(1090,1345); y=178-abs(1258-x)*.26+rng.randint(-8,45)
    d.line([(x,y),(x-25,y+18),(x-41,y+23)],fill='#809983',width=2)
ridge([(0,383),(530,354),(790,310),(1010,286),(1100,244),(1190,213),(1290,232),(1385,197),(1460,222),(1560,173),(1650,153),(1800,137)],'#587767')
for x in range(650,1810,5):
    y=339-(x-650)*.14+math.sin(x/62)*12
    pine(x,y,rng.uniform(6,27),'#587767')
points=[(x,378-(x/1800)**1.9*164+17*math.sin(x/90)) for x in range(0,1811,10)]
ridge(points,'#31564b')
for x in range(740,1810,6):
    y=378-(x/1800)**1.9*164+17*math.sin(x/90)
    pine(x,y,rng.uniform(16,47),'#31564b')
ridge([(0,398),(810,391),(1070,353),(1190,354),(1340,318),(1470,329),(1630,295),(1800,267)],'#22463c')
for x in range(1250,1810,11):
    y=352-(x-1250)*.13+12*math.sin(x/44)
    pine(x,y,rng.uniform(30,120)*(x/1800),'#22463c')
# Sparse print grain is baked into the art, so display never needs animation.
p=im.load()
for _ in range(90000):
    x=rng.randrange(w); y=rng.randrange(h); n=rng.choice((-8,7))
    p[x,y]=tuple(max(0,min(255,c+n)) for c in p[x,y])
im.save(Path(__file__).with_name("landscape.webp"),quality=90,method=6)
