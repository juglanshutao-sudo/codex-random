"""Original five-ink relief-print illustration for Last Post. Run with Pillow."""
from PIL import Image,ImageDraw
import math,random
from pathlib import Path
r=random.Random(712)
W,H=1080,465
ink='#183d37'; teal='#32655a'; sage='#86a397'; beige='#e2d7ad'; paper='#f1e7cb'; red='#c25237'
im=Image.new('RGB',(W,H),beige);d=ImageDraw.Draw(im)
def poly(pts,c):d.polygon(pts,fill=c)
def line(pts,c,w=2):d.line(pts,fill=c,width=w)
def box(b,c):d.rectangle(b,fill=c)
# Ink grain follows the horizontal grain of the carved sky.
for y in range(0,295,5):
 for x in range(r.randrange(0,25),W,28):
  if r.random()<.62:line((x,y,x+r.randrange(3,31),y),paper,r.choice([1,1,2]))
d.ellipse((490,57,700,267),fill=red)
for y in range(68,257,5):
 dx=int(math.sqrt(max(0,105**2-(y-162)**2)));left=595-dx;right=595+dx
 for _ in range(3):
  x=r.randint(left,right);line((x,y,min(right,x+r.randint(3,16)),y),beige,1)
for xx,yy,scale in [(58,84,1),(394,101,.65),(724,55,.75),(315,56,.45)]:
 for j in range(5):
  x=xx+int(scale*(abs(j-2)*18));y=yy+j*4;line((x,y,x+int(scale*(157-abs(j-2)*40)),y),sage,2)
poly([(0,202),(35,194),(61,201),(94,179),(124,185),(164,164),(194,172),(222,147),(246,151),(286,128),(312,145),(342,136),(386,179),(427,171),(481,214),(516,205),(557,222),(618,204),(670,218),(722,194),(784,219),(840,196),(1080,225),(1080,289),(0,289)],sage)
poly([(0,217),(94,202),(156,213),(230,183),(297,199),(352,190),(413,215),(486,216),(515,237),(622,237),(688,227),(734,236),(818,219),(1080,213),(1080,289),(0,289)],teal)
# Roofs and chimneys along the opposite shore.
for xx in range(0,477,13):
 y=214+r.randint(-8,12)+int((xx/477)**2*13);w=r.randint(11,28);h=r.randint(13,32)
 box((xx,y,xx+w,254),beige);poly([(xx-2,y),(xx+w//2,y-h//3),(xx+w+2,y)],ink)
 for k in range(2,w,6):box((xx+k,y+4,xx+k+2,y+9),teal)
for x,y in [(48,170),(169,164),(342,176)]:
 box((x,y,x+5,222),ink);box((x-2,y-3,x+7,y),ink)
box((0,251,1080,H),sage)
for y in range(253,465,4):
 for _ in range(20):
  x=r.randrange(W); length=r.randint(5,68)*max(1,int((y-230)/75))
  line((x,y,min(W,x+length),y),r.choice([paper,teal,beige]),r.choice([1,2]))
# Right-hand headland and carved strata.
coast=[(531,465),(621,407),(679,396),(704,365),(755,354),(786,305),(822,301),(850,279),(899,268),(927,273),(948,257),(986,264),(1008,246),(1080,241),(1080,465)]
poly(coast,ink)
for _ in range(480):
 x=r.randrange(680,1080);y=r.randrange(272,H)
 if im.getpixel((x,y))==(24,61,55):
  line((x,y,x+r.randrange(3,19),y-r.randrange(1,7)),r.choice([teal,sage]),1)
# Tower, its shuttered lantern, rail and stonework.
poly([(844,282),(871,137),(904,137),(929,278)],paper)
poly([(889,141),(904,137),(929,278),(900,280)],teal)
for y in range(143,277,7):
 a=int(870-(y-140)*.18);b=int(902+(y-140)*.2)
 line((a,y,a+max(2,(b-a)//3),y),beige,2)
 line((b-11,y+1,b,y+1),sage,2)
poly([(858,135),(912,135),(903,144),(868,144)],ink)
box((867,106,905,131),ink)
for x in [872,882,892]:box((x,109,x+6,126),beige)
box((860,129,911,133),ink);line((857,127,914,127),ink,2)
for x in range(858,915,7):line((x,121,x,131),ink,2)
line((856,121,915,121),ink,2)
poly([(862,106),(887,88),(911,106)],ink);line((887,84,887,95),ink,3)
for x,y in [(881,160),(876,204),(885,247)]:box((x,y,x+5,y+13),ink)
poly([(785,291),(814,261),(841,281),(841,297)],beige);poly([(782,289),(813,254),(844,277),(841,284),(813,265)],red);box((817,282,824,297),ink)
# Pilot cutter moored against the tide, with rigging.
poly([(132,310),(176,319),(337,315),(355,304),(332,329),(300,336),(179,332)],ink)
poly([(193,313),(213,298),(281,299),(295,315)],teal)
box((217,299,247,309),beige);box((252,299,275,308),sage)
line((250,170,250,318),ink,5)
poly([(246,177),(242,293),(157,298)],paper);poly([(256,188),(320,293),(256,285)],beige)
for y in range(212,291,12):
 line((int(246-(y-177)*.67),y,241,y-2),sage,1)
line((250,173,146,312),ink,2);line((250,177,338,312),ink,2)
poly([(249,172),(250,150),(284,156),(250,163)],red)
for x,y in [(516,108),(537,99),(458,138),(731,128),(355,102)]:
 line([(x-7,y-2),(x,y+2),(x+7,y-3)],ink,2)
# Near pier and railing cut in silhouette.
poly([(0,384),(166,378),(218,390),(0,414)],ink)
for x in [18,93,152]:
 poly([(x,393),(x+12,393),(x+9,447),(x+2,450)],ink)
for x in [9,58,109,158]:box((x,353,x+4,384),ink)
line((0,363,162,354),ink,3)
# Slight dry-ink texture across all solid areas.
for _ in range(11700):
 x=r.randrange(W);y=r.randrange(H);c=im.getpixel((x,y))
 factor=r.choice([.84,.90,1.09,1.13]);d.point((x,y),fill=tuple(min(255,int(n*factor)) for n in c))
im.save(Path(__file__).with_name('harbour.webp'),quality=89,method=6)
