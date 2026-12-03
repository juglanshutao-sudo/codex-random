"""Original small woodcut-style game illustrations. Python + Pillow, no external assets."""
from pathlib import Path
from PIL import Image, ImageDraw
from random import Random
import math
out=Path(__file__).resolve().parents[1]/'art'
out.mkdir(exist_ok=True)
r=Random(614)
N=160
ink='#333b33'; shadow='#394139'; dark='#39483e'; ochre='#a38142'; sand='#e6d9b8'; light='#f6e9c7'; red='#a63f2d'; teal='#436957'
def new():
 global im,d
 im=Image.new('RGBA',(N,N));d=ImageDraw.Draw(im)
def poly(pts,fill,edge=ink,w=3):
 d.polygon(pts,fill=fill)
 if edge:d.line(pts+[pts[0]],fill=edge,width=w,joint='curve')
def line(pts,c=ink,w=3): d.line(pts,fill=c,width=w,joint='curve')
def ellipse(bounds,fill,edge=ink,w=3): d.ellipse(bounds,fill=fill,outline=edge,width=w)
def save(name):
 im.resize((128,128),Image.Resampling.LANCZOS).save(out/(name+'.png'),optimize=True)
def stone(x,y,w,h):
 poly([(x+3,y+1),(x+w-7,y),(x+w,y+4),(x+w-1,y+h-3),(x+w-5,y+h),(x+2,y+h),(x,y+h-4)],r.choice(['#5d6350','#666c58','#585f50','#626a54']),'#373d32',3)
 line([(x+5,y+5),(x+w-7,y+4)],'#899076',2)
 for _ in range(w//6):
  a=r.randint(x+4,x+w-8);b=r.randint(y+6,y+h-3);line([(a,b),(a+r.randint(2,6),b-2)],'#404a3d',1)
new()
d.rectangle((0,0,160,160),fill='#474d40')
for row in range(5):
 x=-32 if row%2 else -5
 while x<160:
  w=r.randint(49,76);stone(x,row*34-5,w,32);x+=w+2
save('stone')
new()
# Burin marks on an effaced law.
d.rectangle((0,0,160,160),fill='#62675b')
for i in range(95):
 x,y=r.randrange(160),r.randrange(160);line([(x,y),(x+r.randrange(4,24),y-4)],r.choice(['#767c6b','#4f594c']),2)
line([(3,2),(151,2),(157,8)],'#a4a38b',4);line([(1,152),(5,157),(156,157)],'#383f36',6);save('rubble')
new()
ellipse((28,113,132,135),'#bdb599',None)
poly([(57,104),(70,103),(70,126),(52,128),(52,122),(58,120)],ink)
poly([(83,104),(97,102),(103,121),(110,124),(109,129),(89,128)],ink)
poly([(57,61),(71,57),(91,58),(103,66),(117,86),(106,93),(99,84),(104,113),(87,119),(72,114),(51,117),(56,84),(45,94),(37,88)],red)
poly([(70,59),(81,68),(90,59),(97,65),(80,80),(66,65)],light)
poly([(68,36),(91,35),(96,50),(88,62),(75,62),(67,53)],'#c39968')
line([(73,49),(77,49)],ink,2);line([(85,49),(89,49)],ink,2)
poly([(32,47),(42,41),(59,36),(65,21),(80,13),(95,22),(101,36),(122,42),(129,48),(106,51),(80,46),(50,51)],dark)
line([(42,44),(79,39),(117,44)],'#b5b49a',3)
line([(63,35),(79,26),(96,36)],'#848b73',2)
line([(58,88),(99,88)],ink,6);line([(68,93),(64,108)],'#702d26',3);line([(83,93),(88,110)],'#702d26',3)
poly([(99,81),(107,81),(118,94),(109,98)],'#c39968')
save('officer')
for opened in [False,True]:
 new();ellipse((12,119,149,142),'#bbb297',None)
 poly([(22,64),(38,61),(40,127),(24,132)],'#61715b')
 poly([(119,62),(135,65),(136,131),(119,127)],'#61715b')
 if not opened:
  poly([(41,65),(115,65),(116,123),(41,124)],'#9c8052')
  for x in range(44,115,10):line([(x,68),(x,121)],'#5c513c',2)
  for y in [84,106]:d.rectangle((42,y,115,y+4),fill='#514c3c')
 else:
  poly([(41,64),(57,72),(57,114),(41,126)],'#af966a');poly([(117,64),(103,72),(103,114),(117,126)],'#af966a')
 poly([(15,62),(33,52),(49,36),(109,35),(124,52),(144,60),(138,66),(21,68)],teal)
 for x in range(34,125,10):
  line([(max(49,min(x,110)),39),(x,56)],'#849a7d',2)
 line([(17,60),(77,59),(142,58)],light,2);line([(45,35),(111,34)],ink,5)
 save('open' if opened else 'gate')
new()
ellipse((18,112,141,138),'#bfb59a',None)
poly([(32,121),(31,52),(44,32),(62,25),(103,25),(122,39),(128,55),(127,121),(106,121),(106,65),(96,52),(67,52),(55,62),(54,121)],'#bd944c')
line([(38,116),(38,55),(50,39),(66,33),(99,33),(113,41)],light,4)
line([(79,37),(79,49)],ink,3);line([(42,62),(54,66)],ink,3);line([(110,70),(124,68)],ink,3)
poly([(64,88),(85,88),(85,78),(102,96),(85,114),(85,104),(64,104)],'#64552f')
save('exit')
new()
for box,c in [((26,30,135,139),'#b4a786'),((23,22,135,130),'#51725d'),((30,29,128,123),'#6f9275'),((40,39,118,114),'#526e59')]:ellipse(box,c,ink,3)
for i in range(12):
 a=i*math.pi/6
 def at(rad):return (int(79+rad*math.cos(a)),int(76+rad*math.sin(a)))
 line([at(42),at(45)],light,3)
poly([(79,53),(102,76),(79,99),(56,76)],sand,ink,2)
poly([(79,63),(91,76),(79,88),(67,76)],teal,ink,2)
save('eye')
new()
poly([(39,127),(39,47),(49,29),(66,24),(96,24),(114,40),(117,127)],'#a9a58e');line([(48,119),(48,49),(60,35),(94,35)],light,3)
for y in [53,68,83]:line([(62,y),(94,y)],ink,3)
poly([(31,127),(123,127),(130,138),(26,138)],'#777c68')
save('marker')
