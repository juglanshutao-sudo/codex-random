"""Original four-ink coastal radio illustration. Rebuild with Pillow."""
from PIL import Image, ImageDraw
import math,random,pathlib
rng=random.Random(701)
W,H=620,248
im=Image.new('RGB',(W,H),'#174c4c')
d=ImageDraw.Draw(im)
dark='#103d3c'; middle='#2b6060'; light='#67918a'; cream='#ddd4a5'; rust='#f5a36e'
for xx in range(0,W,7):
 for yy in range(0,H,7):
  if rng.random()<.35:d.point((xx,yy),fill=middle)
# Thin arcs of transmission over the water
cx,cy=377,60
for r in (21,34,49,69,95,124,157):
 d.arc((cx-r,cy-r,cx+r,cy+r),200,340, fill=light if r<50 else middle,width=1)
# Distant signal sun with printed screen lines
d.ellipse((470,25,536,91), fill=rust)
for y in range(60,91,4):
 for x in range(470,537):
  if (x-503)**2+(y-58)**2<32**2:d.point((x,y), fill='#b47e61')
for x,y in [(454,48),(526,103),(412,76),(573,43)]:
 d.line([(x,y),(x+5,y+2),(x+8,y+1)],fill=cream,width=1)
# Sea lanes in varying lengths
d.rectangle((0,159,W,H),fill=middle)
for i in range(370):
 y=rng.randint(161,H);x=rng.randint(0,W);ln=int(rng.uniform(2,18)*(1+(y-160)/100))
 d.line((x,y,x+ln,y),fill=rng.choice([dark,light,'#487a74',middle]),width=1)
d.line((40,157,W,157),fill=light,width=1)
# Distant islets / contour bands
d.polygon([(480,159),(494,153),(515,153),(526,148),(542,150),(549,146),(579,148),(602,155),(620,154),(620,163)],fill='#446f68')
ridge=[(141,182),(159,178),(186,177),(210,171),(240,168),(257,160),(288,153),(305,140),(330,137),(342,130),(369,129),(390,117),(404,116),(429,125),(444,138),(458,140),(471,150),(481,152),(494,160),(511,162),(531,171),(547,173),(563,180),(583,182)]
d.polygon(ridge+[(585,186),(563,192),(528,191),(512,198),(473,201),(428,206),(393,202),(358,208),(322,201),(269,204),(231,197),(209,196),(192,191),(162,188)], fill=dark)
d.line(ridge, fill=light,width=2)
for i in range(330):
 x=rng.randrange(241,507);y=rng.randrange(140,202)
 if im.getpixel((x,y))==(16,61,60):
  l=rng.randrange(2,7);d.line((x,y,x-l,y+l//2),fill=middle)
# Small station, glazed hut, utility poles
d.polygon([(371,124),(371,110),(388,105),(408,112),(408,122)],fill=cream)
d.polygon([(366,111),(387,101),(412,110),(409,114),(387,106),(371,114)],fill=dark)
d.line((390,108,390,124),fill=dark,width=1)
for x in [375,381,396,402]:d.rectangle((x,114,x+2,118),fill=dark)
for x,y in [(282,151),(306,139),(325,135)]:
 d.line((x,y-18,x,y+1),fill=dark,width=2);d.line((x-3,y-15,x+3,y-15),fill=cream)
d.line([(282,136),(294,136),(306,124),(317,127),(325,119),(345,121)],fill=middle)
# Steel lattice tower
d.polygon([(352,135),(371,65),(376,33),(380,65),(398,128),(390,127),(376,68),(359,135)],fill=dark)
d.line([(350,137),(370,66),(376,31),(381,68),(398,129)], fill=cream,width=2)
for y in [68,79,91,104,117,129]:
 wid=(y-47)*.24
 d.line((376-wid,y,376+wid,y),fill=light,width=2)
 if y<127:
  d.line((376-wid,y,376+wid+2,y+11),fill=cream)
  d.line((376+wid,y,376-wid-2,y+11),fill=light)
d.line((376,14,376,49),fill=cream,width=2)
d.ellipse((373,13,379,19),fill=rust)
for y,w in [(24,7),(30,10),(36,13)]: d.line((376-w,y,376+w,y),fill=cream)
d.line((376,47,333,141),fill=light);d.line((376,47,425,130),fill=light)
# Darkened edge naturally blends artwork into board text.
bg=(23,76,76)
for x in range(135):
 alpha=x/134
 for y in range(H):
  p=im.getpixel((x,y));im.putpixel((x,y),tuple(round(a+(b-a)*alpha) for a,b in zip(bg,p)))
im.save(pathlib.Path(__file__).with_name('north-head.png'),optimize=True)
